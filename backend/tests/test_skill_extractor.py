import pytest

from app.core.constants import MAX_EVIDENCE_PER_SKILL, MAX_SNIPPET_LENGTH
from app.models.skill import Skill
from app.repositories.skill_repository import SkillRepository
from app.schemas.extracted_skill import ExtractedSkill
from app.services.skill_extractor import extract_skills


@pytest.fixture
def dictionary(db) -> list[Skill]:
    return SkillRepository(db).list_all()


def by_name(skills: list[ExtractedSkill]) -> dict[str, ExtractedSkill]:
    return {skill.skill: skill for skill in skills}


def names(text: str, dictionary: list[Skill]) -> set[str]:
    # Offers have no implies relation, so this shows only what is written in the text
    return set(by_name(extract_skills(text, "offer", dictionary)))


class TestSkillMatching:
    def test_matches_whole_tokens_only(self, dictionary):
        assert names("Built frontends in JavaScript", dictionary) == {"JavaScript"}

    @pytest.mark.parametrize("text, expected", [
        ("Deployed on k8s", "Kubernetes"),
        ("Skills: JS, Docker", "JavaScript"),
        ("Stored files in S3", "Amazon S3"),
    ])
    def test_alias_gives_canonical_name(self, dictionary, text, expected):
        assert expected in names(text, dictionary)

    def test_longest_match_wins(self, dictionary):
        assert names("Built services in Spring Boot", dictionary) == {"Spring Boot"}

    @pytest.mark.parametrize("term", ["C++", "C#", ".NET", "Node.js", "CI/CD"])
    @pytest.mark.parametrize("template", ["{}", "Skills: {}, Docker", "Worked with {} daily", "Tools ({})", "- {}"])
    def test_names_with_special_characters(self, dictionary, term, template):
        assert term in names(template.format(term), dictionary)

    @pytest.mark.parametrize("text, expected", [
        ("Senior C#/.NET Developer", {"C#", ".NET"}),
        ("C++/Java background", {"C++", "Java"}),
        ("Python/Django projects", {"Python", "Django"}),
    ])
    def test_names_joined_with_a_slash(self, dictionary, text, expected):
        assert names(text, dictionary) == expected

    def test_case_insensitive_for_longer_terms(self, dictionary):
        assert {"Python", "Docker"} <= names("python and DOCKER", dictionary)

    def test_non_breaking_hyphen_from_pdf(self, dictionary):
        assert names("Experience with scikit‑learn", dictionary) == {"scikit-learn"}


class TestAmbiguousTerms:
    @pytest.mark.parametrize("text, rejected", [
        ("Worked with the rest of the team", "REST API"),
        ("Solid knowledge of Java", "SOLID"),
        ("Ability to react quickly", "React"),
        ("Exchange in the spring semester", "Spring"),
        ("I excel at teamwork", "Microsoft Excel"),
        ("Exploratory Data Analysis (EDA)", "Event-Driven Architecture"),
        ("Consent under the General Data Protection Regulation", "GDPR"),
    ])
    def test_ordinary_word_is_not_a_skill(self, dictionary, text, rejected):
        assert rejected not in names(text, dictionary)

    @pytest.mark.parametrize("text", ["Ability to react quickly", "Exchange in the spring semester"])
    def test_ordinary_word_implies_nothing_in_a_cv(self, dictionary, text):
        assert extract_skills(text, "cv", dictionary) == []

    def test_known_limitation_capitalized_word_at_line_start(self, dictionary):
        # The letter case is the only signal, so this spelling cannot be told apart from the framework
        assert set(by_name(extract_skills("Spring semester exchange", "cv", dictionary))) == {"Spring", "Java"}

    @pytest.mark.parametrize("text, expected", [
        ("Built a REST API", "REST API"),
        ("Built REST services", "REST API"),
        ("SOLID principles", "SOLID"),
        ("Frontend in React", "React"),
        ("Services in Spring Boot", "Spring Boot"),
        ("Services in spring boot", "Spring Boot"),
        ("Reports in Excel", "Microsoft Excel"),
    ])
    def test_term_in_dictionary_spelling_is_recognized(self, dictionary, text, expected):
        assert expected in names(text, dictionary)


class TestShortTerms:
    def test_recognized_in_a_skill_list(self, dictionary):
        assert {"Go", "R"} <= names("Skills: Python, Go, R, Docker", dictionary)

    @pytest.mark.parametrize("text", ["Skills: Java, Python, Go", "Python, Go", "Go, Python, Rust"])
    def test_go_is_recognized_at_any_position_in_a_list(self, dictionary, text):
        assert "Go" in names(text, dictionary)

    @pytest.mark.parametrize("text", [
        "go to the office",
        "ai is everywhere",
        "c and r are letters",
        "ml of water",
    ])
    def test_lowercase_is_ordinary_text(self, dictionary, text):
        assert names(text, dictionary) == set()

    def test_alias_of_go(self, dictionary):
        assert "Go" in names("Golang", dictionary)


class TestNoGuessing:
    def test_interpretation_does_not_create_a_skill(self, dictionary):
        assert names("implemented controllers and endpoints", dictionary) == set()

    @pytest.mark.parametrize("kind", ["cv", "offer"])
    def test_text_without_skills_gives_empty_list(self, dictionary, kind):
        assert extract_skills("Friendly person who likes hiking.\n\nLives in Warsaw.", kind, dictionary) == []


class TestCVSections:
    @pytest.mark.parametrize("heading, section", [
        ("Experience", "experience"),
        ("WORK EXPERIENCE", "experience"),
        ("Doświadczenie zawodowe", "experience"),
        ("Projects", "projects"),
        ("Projekty", "projects"),
        ("Education", "education"),
        ("Wykształcenie", "education"),
        ("Technical Skills", "skills"),
        ("Umiejętności", "skills"),
        ("Experience:", "experience"),
    ])
    def test_heading_sets_section(self, dictionary, heading, section):
        result = extract_skills(f"{heading}\nWorked with Docker", "cv", dictionary)
        assert by_name(result)["Docker"].evidence[0].section == section

    def test_skills_on_the_heading_line(self, dictionary):
        docker = by_name(extract_skills("Skills: Python, Docker", "cv", dictionary))["Docker"]
        assert docker.weight == 0.6
        assert docker.evidence[0].section == "skills"
        assert docker.evidence[0].snippet == "Skills: Python, Docker"

    def test_label_with_content_does_not_change_the_section(self, dictionary):
        text = "Projects\nTechnologies: Python\nBuilt a service in Docker"
        result = by_name(extract_skills(text, "cv", dictionary))
        assert result["Python"].evidence[0].section == "skills"
        assert result["Docker"].evidence[0].section == "projects"

    @pytest.mark.parametrize("line", [
        "Experience, Acme Corp",
        "Experience 2019",
        "Education 01.2019 - 06.2023",
        "Short line with experience inside it",
        "Współpraca z klientem",
    ])
    def test_line_is_not_a_heading(self, dictionary, line):
        result = extract_skills(f"Projects\n{line}\nWorked with Docker", "cv", dictionary)
        assert by_name(result)["Docker"].evidence[0].section == "projects"

    def test_date_and_comma_lines_do_not_start_a_section(self, dictionary):
        text = "Experience, Acme Corp\nExperience 2019\nWorked with Docker"
        assert by_name(extract_skills(text, "cv", dictionary))["Docker"].evidence[0].section == "other"

    def test_short_line_without_keyword_stays_in_current_section(self, dictionary):
        text = "Experience\nAcme Corp\nSoftware Engineer\nWorked with Docker"
        assert by_name(extract_skills(text, "cv", dictionary))["Docker"].evidence[0].section == "experience"

    def test_text_before_first_heading_is_other(self, dictionary):
        docker = by_name(extract_skills("Worked with Docker\nExperience\nAcme", "cv", dictionary))["Docker"]
        assert docker.evidence[0].section == "other"
        assert docker.weight == 0.7

    def test_skill_in_a_line_taken_for_a_heading_is_not_lost(self, dictionary):
        docker = by_name(extract_skills("Docker experience", "cv", dictionary))["Docker"]
        assert docker.evidence[0].section == "experience"


class TestEvidence:
    @pytest.mark.parametrize("bullet", ["-", "*", "•", "–", "·"])
    def test_bullet_is_removed_from_snippet(self, dictionary, bullet):
        result = extract_skills(f"Experience\n  {bullet} Built services in Docker", "cv", dictionary)
        assert by_name(result)["Docker"].evidence[0].snippet == "Built services in Docker"

    def test_snippet_is_truncated(self, dictionary):
        result = extract_skills("Docker " + "x" * 500, "cv", dictionary)
        assert len(by_name(result)["Docker"].evidence[0].snippet) == MAX_SNIPPET_LENGTH

    def test_evidence_count_is_limited(self, dictionary):
        text = "\n".join(f"Docker usage number {index}" for index in range(MAX_EVIDENCE_PER_SKILL + 2))
        assert len(by_name(extract_skills(text, "cv", dictionary))["Docker"].evidence) == MAX_EVIDENCE_PER_SKILL

    def test_one_line_gives_one_piece_of_evidence(self, dictionary):
        result = extract_skills("JavaScript (JS) and javascript", "offer", dictionary)
        assert len(by_name(result)["JavaScript"].evidence) == 1


class TestCVWeights:
    @pytest.mark.parametrize("heading, weight", [
        ("Experience", 1.0),
        ("Projects", 0.9),
        ("Education", 0.7),
        ("Skills", 0.6),
    ])
    def test_section_weight(self, dictionary, heading, weight):
        result = extract_skills(f"{heading}\nWorked with Docker", "cv", dictionary)
        assert by_name(result)["Docker"].weight == weight

    def test_strongest_evidence_decides_and_goes_first(self, dictionary):
        text = "Skills\nDocker, Git\nExperience\nDeployed apps with Docker"
        docker = by_name(extract_skills(text, "cv", dictionary))["Docker"]
        assert docker.weight == 1.0
        assert [evidence.section for evidence in docker.evidence] == ["experience", "skills"]

    def test_result_sorted_by_weight_then_name(self, dictionary):
        text = "Skills\nTerraform\nExperience\nWorked with Redis and Docker"
        result = extract_skills(text, "cv", dictionary)
        assert [skill.skill for skill in result] == ["Docker", "Redis", "Terraform"]


class TestImplies:
    def test_implied_skill_is_inferred_with_source_evidence(self, dictionary):
        result = by_name(extract_skills("Experience\nBuilt services in Spring Boot", "cv", dictionary))
        java = result["Java"]
        assert java.inferred is True
        assert java.weight == 0.8
        assert java.evidence == result["Spring Boot"].evidence

    def test_chain_applies_the_factor_once(self, dictionary):
        result = by_name(extract_skills("Experience\nBuilt a frontend in Angular", "cv", dictionary))
        assert result["TypeScript"].inferred is True
        assert result["TypeScript"].weight == 0.8
        assert result["JavaScript"].inferred is True
        assert result["JavaScript"].weight == 0.8

    def test_inferred_weight_is_rounded(self, dictionary):
        result = by_name(extract_skills("Projects\nBuilt services in Spring Boot", "cv", dictionary))
        assert result["Java"].weight == 0.72

    def test_direct_entry_wins_over_inferred(self, dictionary):
        result = by_name(extract_skills("Experience\nJava and Spring Boot", "cv", dictionary))
        assert result["Java"].inferred is False
        assert result["Java"].weight == 1.0

    def test_direct_entry_gets_the_higher_inferred_weight(self, dictionary):
        result = by_name(extract_skills("Experience\nSpring Boot\nSkills\nJava", "cv", dictionary))
        java = result["Java"]
        assert java.inferred is False
        assert java.weight == 0.8
        assert [evidence.section for evidence in java.evidence] == ["skills"]

    def test_strongest_source_decides(self, dictionary):
        text = "Skills\nDjango\nExperience\nBuilt an API in FastAPI"
        python = by_name(extract_skills(text, "cv", dictionary))["Python"]
        assert python.weight == 0.8
        assert python.evidence[0].section == "experience"

    @pytest.mark.parametrize("source, implied", [("Scrum", "Agile"), ("PostgreSQL", "Relational Databases")])
    def test_dictionary_implies(self, dictionary, source, implied):
        result = by_name(extract_skills(f"Experience\nWorked with {source}", "cv", dictionary))
        assert result[implied].inferred is True

    def test_cycle_in_implies_terminates(self):
        cycle = [
            Skill(name="Alphaskill", aliases=[], implies=["Betaskill"]),
            Skill(name="Betaskill", aliases=[], implies=["Alphaskill"]),
        ]
        result = by_name(extract_skills("Experience\nUsed Alphaskill", "cv", cycle))
        assert result["Alphaskill"].inferred is False
        assert result["Alphaskill"].weight == 1.0
        assert result["Betaskill"].inferred is True


class TestOfferWeights:
    @pytest.mark.parametrize("heading, weight", [
        ("Requirements", 2.0),
        ("Wymagania", 2.0),
        ("Responsibilities", 1.5),
        ("Obowiązki", 1.5),
        ("Nice to have", 1.0),
        ("Mile widziane", 1.0),
        ("About us", 0.5),
        ("O nas", 0.5),
        ("Profile & Skills", 2.0),
        ("Essential Experience And Skills", 2.0),
        ("Core Technical Foundation (Essential):", 2.0),
        ("What You'll Bring", 2.0),
        ("Desirable Experience", 1.0),
        ("What You'll Do", 1.5),
    ])
    def test_section_weight(self, dictionary, heading, weight):
        result = extract_skills(f"{heading}\nWorking with Docker", "offer", dictionary)
        assert by_name(result)["Docker"].weight == weight

    def test_project_in_a_requirement_is_not_a_heading(self, dictionary):
        sql = by_name(extract_skills("Requirements\nProject management\nSQL", "offer", dictionary))["SQL"]
        assert sql.weight == 2.0
        assert sql.evidence[0].section == "requirements"

    def test_about_the_job_is_a_heading(self, dictionary):
        docker = by_name(extract_skills("About the job\nWorking with Docker", "offer", dictionary))["Docker"]
        assert docker.weight == 0.5
        assert docker.evidence[0].section == "about"

    def test_preferred_qualifications_are_not_requirements(self, dictionary):
        result = extract_skills("Preferred qualifications\nWorking with Docker", "offer", dictionary)
        assert by_name(result)["Docker"].weight == 1.0

    def test_requirements_on_the_heading_line(self, dictionary):
        java = by_name(extract_skills("Requirements: Java, SQL", "offer", dictionary))["Java"]
        assert java.weight == 2.0
        assert java.evidence[0].section == "requirements"

    @pytest.mark.parametrize("line", ["Docker is a plus", "docker IS AN ADVANTAGE", "Docker mile widziane", "Docker będzie atutem"])
    def test_optional_phrase_overrides_section(self, dictionary, line):
        result = extract_skills(f"Requirements\n{line}", "offer", dictionary)
        assert by_name(result)["Docker"].weight == 1.0

    @pytest.mark.parametrize("line", ["Docker is required", "Must have Docker", "Docker wymagany"])
    def test_required_phrase_overrides_section(self, dictionary, line):
        result = extract_skills(f"About us\n{line}", "offer", dictionary)
        assert by_name(result)["Docker"].weight == 2.0

    def test_highest_weight_decides(self, dictionary):
        text = "Nice to have\nDocker\nRequirements\nDocker"
        docker = by_name(extract_skills(text, "offer", dictionary))["Docker"]
        assert docker.weight == 2.0
        assert [evidence.section for evidence in docker.evidence] == ["requirements", "nice_to_have"]

    def test_skill_only_in_benefits_is_skipped(self, dictionary):
        result = extract_skills("Requirements\nPython\nBenefits\nDocker training", "offer", dictionary)
        assert set(by_name(result)) == {"Python"}

    def test_label_with_content_does_not_leave_benefits(self, dictionary):
        result = extract_skills("Benefits\nReferral Bonus: earn money\nDocker training", "offer", dictionary)
        assert "Docker" not in by_name(result)

    def test_skill_in_benefits_and_requirements_is_kept(self, dictionary):
        result = extract_skills("Requirements\nDocker\nBenefits\nDocker training", "offer", dictionary)
        assert by_name(result)["Docker"].weight == 2.0

    def test_offer_without_headings_is_required_and_unknown(self, dictionary):
        docker = by_name(extract_skills("We build things with Docker", "offer", dictionary))["Docker"]
        assert docker.weight == 2.0
        assert docker.evidence[0].section == "unknown"

    def test_implies_is_not_used(self, dictionary):
        result = by_name(extract_skills("Requirements\nSpring Boot", "offer", dictionary))
        assert set(result) == {"Spring Boot"}
        assert result["Spring Boot"].inferred is False
