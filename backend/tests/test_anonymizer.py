import pytest

from app.services.anonymizer import anonymize


class TestAnonymize:
    @pytest.mark.parametrize("text, expected", [
        ("Contact: jan.kowalski@example.com", "Contact: [EMAIL]"),
        ("jan@github.com", "[EMAIL]"),
        ("+48 600 700 800", "[PHONE]"),
        ("(+48) 600-700-800", "[PHONE]"),
        ("Phone 600700800.", "Phone [PHONE]."),
        ("https://github.com/jkowalski/repo", "[URL]"),
        ("www.jkowalski.dev", "[URL]"),
        ("linkedin.com/in/jkowalski", "[URL]"),
        ("GitHub.com/jkowalski", "[URL]"),
        (
            "jan@example.com | +48 600 700 800 | linkedin.com/in/jan",
            "[EMAIL] | [PHONE] | [URL]",
        ),
        ("github.com/jan, https://jan.dev; Python", "[URL], [URL]; Python"),
    ])
    def test_replaces_personal_data(self, text, expected):
        assert anonymize(text) == expected

    @pytest.mark.parametrize("text", [
        "Software Engineer, 2019 - 2021",
        "01.2019 - 12.2021",
        "10/2019 - 06/2021",
        "2019-2021",
        "Salary 15 000 - 20 000 PLN",
        "Python 3.12, 5+ years",
        "Node.js/Express, ASP.NET, Vue.js",
        "GitHub Actions, C#/.NET",
    ])
    def test_keeps_dates_numbers_and_skills(self, text):
        assert anonymize(text) == text
