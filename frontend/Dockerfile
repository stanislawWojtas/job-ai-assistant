FROM node:26-alpine AS builder

WORKDIR /app

COPY package.json package-lock.json ./

RUN npm ci

COPY . .

EXPOSE 5173
CMD [ "npm", "run", "dev", "--", "--host", "0.0.0.0" ]

# # ETAP 2: Serwowanie plików produkcyjnych (Nginx)
# FROM nginx:alpine

# # Usuwamy domyślne pliki powitalne Nginxa
# RUN rm -rf /usr/share/nginx/html/*

# # Kopiujemy ZBUDOWANE pliki z Etapu 1
# COPY --from=builder /app/dist /usr/share/nginx/html

# # Kopiujemy własną konfigurację Nginx (wymagane dla React Routera)
# COPY nginx.conf /etc/nginx/conf.d/default.conf

# EXPOSE 80
# CMD ["nginx", "-g", "daemon off;"]



