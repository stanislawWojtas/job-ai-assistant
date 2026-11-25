from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import AuthServiceDep, CurrentUser, login_rate_limiter
from app.core.config import settings
from app.core.constants import REFRESH_TOKEN_COOKIE_NAME, REFRESH_TOKEN_COOKIE_PATH
from app.core.security import create_access_token
from app.schemas.user import UserCreate, UserResponse, Token
from app.services.auth_service import EmailAlreadyRegistered, InvalidRefreshToken

router = APIRouter(prefix="/auth", tags=["Auth"])

RefreshTokenCookie = Annotated[str | None, Cookie(alias=REFRESH_TOKEN_COOKIE_NAME)]


def set_refresh_cookie(response: Response, token: str) -> None:
    # httpOnly: JavaScript (and so an XSS attack) can't read it; SameSite=Strict: no CSRF
    response.set_cookie(
        key=REFRESH_TOKEN_COOKIE_NAME,
        value=token,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        path=REFRESH_TOKEN_COOKIE_PATH,
        httponly=True,
        secure=settings.REFRESH_COOKIE_SECURE,
        samesite="strict",
    )


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user"
)
def register(
        payload: UserCreate,
        auth_service: AuthServiceDep
):
    try:
        return auth_service.register_user(payload)
    except EmailAlreadyRegistered:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered"
        )


@router.post(
    "/login",
    response_model=Token,
    summary="Log in and get an access token"
)
def login(
        request: Request,
        response: Response,
        form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
        auth_service: AuthServiceDep
):
    """
    OAuth2 form: 'username' field holds the user's email. The refresh token is set as an httpOnly cookie
    """
    client_ip = request.client.host if request.client else "unknown"
    if not login_rate_limiter.allow(f"{client_ip}:{form_data.username.lower()}"):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please try again later"
        )

    user = auth_service.authenticate_user(form_data.username, form_data.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    set_refresh_cookie(response, auth_service.issue_refresh_token(user.id))
    return Token(access_token=create_access_token(user.id))


@router.post(
    "/refresh",
    response_model=Token,
    summary="Get a new access token using the refresh token cookie"
)
def refresh(
        response: Response,
        auth_service: AuthServiceDep,
        refresh_token: RefreshTokenCookie = None
):
    """
    The refresh token is single use: it is replaced by a new cookie on every call
    """
    invalid = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token")
    if refresh_token is None:
        raise invalid
    try:
        user_id, new_refresh_token = auth_service.rotate_refresh_token(refresh_token)
    except InvalidRefreshToken:
        raise invalid

    set_refresh_cookie(response, new_refresh_token)
    return Token(access_token=create_access_token(user_id))


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Log out: revoke the refresh token and remove its cookie"
)
def logout(
        response: Response,
        auth_service: AuthServiceDep,
        refresh_token: RefreshTokenCookie = None
) -> None:
    """
    The access token stays valid until it expires (at most ACCESS_TOKEN_EXPIRE_MINUTES);
    the frontend drops it from memory
    """
    if refresh_token is not None:
        auth_service.revoke_refresh_token(refresh_token)
    response.delete_cookie(key=REFRESH_TOKEN_COOKIE_NAME, path=REFRESH_TOKEN_COOKIE_PATH)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get the currently logged in user"
)
def read_me(current_user: CurrentUser):
    return current_user
