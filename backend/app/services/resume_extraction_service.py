
import re
from pathlib import Path

from fastapi import HTTPException, status
from docx import Document
from pypdf import PdfReader


MAX_EXTRACTED_CHARACTERS = 100_000


# --------------------------------------------------
# Read resume files
# --------------------------------------------------

def extract_resume_text(file_path: Path) -> str:
    if not file_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume file not found.",
        )

    extension = file_path.suffix.lower()

    try:
        if extension == ".pdf":
            text = _extract_pdf_text(file_path)
        elif extension == ".docx":
            text = _extract_docx_text(file_path)
        elif extension == ".doc":
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="Please upload a PDF or DOCX for automatic extraction.",
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported resume format.",
            )

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Unable to read this resume. Please check the file.",
        ) from exc

    cleaned = _clean_extracted_text(text)

    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No readable text found. The resume may be scanned.",
        )

    return cleaned[:MAX_EXTRACTED_CHARACTERS]


def _extract_pdf_text(file_path: Path) -> str:
    reader = PdfReader(str(file_path))

    if reader.is_encrypted:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Password-protected PDFs are not supported.",
        )

    pages = []

    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            pages.append(page_text)

    return "\n".join(pages)


def _extract_docx_text(file_path: Path) -> str:
    document = Document(str(file_path))
    sections = []

    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            sections.append(paragraph.text)

    for table in document.tables:
        for row in table.rows:
            cells = [
                cell.text.strip()
                for cell in row.cells
                if cell.text.strip()
            ]

            if cells:
                sections.append(" | ".join(cells))

    return "\n".join(sections)


def _clean_extracted_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = text.replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


# --------------------------------------------------
# Section extraction helpers
# --------------------------------------------------

def _normalise_lines(text: str) -> list[str]:
    lines = []

    for line in text.splitlines():
        line = re.sub(r"\s+", " ", line).strip()
        line = line.lstrip("•●▪◦*- ").strip()

        if line:
            lines.append(line)

    return lines


def _get_section(text: str, heading_pattern: str) -> str:
    headings = (
        r"educational\s+qualifications?|educational\s+background|"
        r"academic\s+qualifications?|academic\s+details|"
        r"academic\s+background|academics|"
        r"education(?:\s+details)?|"
        r"technical\s+(?:and|&)\s+non-technical\s+skills|"
        r"technical skills|technical expertise|technologies|skills|"
        r"experience|work experience|projects|"
        r"achievements(?:\s+and\s+certifications)?|"
        r"certifications|internships|languages|hobbies|"
        r"career objective|professional summary|summary"
    )

    heading_line = (
        rf"^\s*(?:{headings})[ \t]*(?::[ \t]*|[ \t]*$)"
    )

    pattern = (
        rf"(?ims)^\s*(?:{heading_pattern})[ \t]*(?::[ \t]*|[ \t]*$)"
        rf"(.*?)(?={heading_line}|\Z)"
    )

    match = re.search(pattern, text)

    return match.group(1).strip() if match else ""


def _clean_academic_line(line: str) -> str:
    line = re.split(
        r"\bCGPA\b\s*[:\-]?",
        line,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0]

    line = re.sub(
        r"\b20\d{2}\s*[-–—]\s*20\d{2}\b",
        "",
        line,
    )

    line = re.sub(r"\s+", " ", line)
    line = line.strip(" ,|:-")

    return line.strip()


_COLLEGE_PATTERN = re.compile(
    r"\b(college|university|institute|institution)\b",
    re.IGNORECASE,
)

_BACHELOR_PATTERN = re.compile(
    r"\b("
    r"B\.?\s*E\.?|B\.?\s*Tech\.?|"
    r"Bachelor(?:'s)?(?:\s+of)?(?:\s+[A-Za-z&.]+){0,8}|"
    r"BCA|B\.?\s*Sc\.?"
    r")\b",
    re.IGNORECASE,
)

_DEGREE_PATTERN = re.compile(
    r"\b("
    r"B\.?\s*E\.?|B\.?\s*Tech\.?|"
    r"Bachelor(?:'s)?(?:\s+of)?(?:\s+[A-Za-z&.]+){0,8}|"
    r"M\.?\s*E\.?|M\.?\s*Tech\.?|"
    r"MBA|BCA|MCA|B\.?\s*Sc\.?|M\.?\s*Sc\.?"
    r")\b",
    re.IGNORECASE,
)

_SECONDARY_PATTERN = re.compile(
    r"\b("
    r"high\s+school|higher\s+secondary|senior\s+secondary|"
    r"secondary\s+school|secondary\s+education|schooling|"
    r"10th|12th|tenth|twelfth|sslc|puc|hsc|cbse|icse|"
    r"class\s*xii|class\s*x"
    r")\b",
    re.IGNORECASE,
)

_YEAR_RANGE_PATTERN = re.compile(
    r"\b(20\d{2})\s*[-–—]\s*(20\d{2})\b"
)

_LABELED_YEAR_PATTERN = re.compile(
    r"(?i)(?:graduation year|year of graduation|"
    r"expected graduation|passing year)\s*[:\-]?\s*(20\d{2})"
)

_EDUCATION_HEADING = (
    r"educational\s+qualifications?|"
    r"educational\s+background|"
    r"academic\s+qualifications?|"
    r"academic\s+details|"
    r"academic\s+background|"
    r"academics|"
    r"education(?:\s+details)?"
)


def _is_secondary_school_line(line: str) -> bool:
    if _SECONDARY_PATTERN.search(line):
        return True

    if re.search(r"\bschool\b", line, re.IGNORECASE):
        return _COLLEGE_PATTERN.search(line) is None

    return False


def _is_college_line(line: str) -> bool:
    return (
        _COLLEGE_PATTERN.search(line) is not None
        and not _is_secondary_school_line(line)
    )


def _is_year_only_line(line: str) -> bool:
    without_years = _YEAR_RANGE_PATTERN.sub(" ", line)
    without_years = re.sub(r"\b20\d{2}\b", " ", without_years)
    return re.sub(r"[^A-Za-z]", "", without_years) == ""


def _degree_text_from_line(line: str) -> str:
    parts = re.split(r"\s*\|\s*", line)

    for part in parts:
        if _DEGREE_PATTERN.search(part):
            return _clean_academic_line(part)[:150]

    return _clean_academic_line(line)[:150]


def _college_name_from_line(line: str) -> str:
    parts = re.split(r"\s*\|\s*", line)
    chosen = ""

    for part in parts:
        if _is_college_line(part):
            chosen = part
            break

    if not chosen:
        return ""

    chosen = _DEGREE_PATTERN.sub(" ", chosen)
    chosen = re.sub(r"\([^)]*\)", " ", chosen)
    return _clean_academic_line(chosen)[:150]


def _years_on_line(line: str) -> list[int]:
    years = [
        int(match.group(2))
        for match in _YEAR_RANGE_PATTERN.finditer(line)
    ]

    labeled = _LABELED_YEAR_PATTERN.search(line)

    if labeled:
        years.append(int(labeled.group(1)))

    return years


def _cgpa_values(lines: list[str]) -> list[float]:
    values = []

    for line in lines:
        for match in re.finditer(
            r"(?i)\bCGPA\s*[:\-]?\s*(\d{1,2}(?:\.\d{1,2})?)",
            line,
        ):
            value = float(match.group(1))

            if 0 <= value <= 10:
                values.append(value)

    return values


def _choose_college_index(
    degree_index: int,
    college_indexes: list[int],
) -> int | None:
    nearby = [
        index for index in college_indexes
        if abs(index - degree_index) <= 3
    ]

    if len(nearby) == 1:
        return nearby[0]

    if len(nearby) > 1:
        ranked = sorted(
            (abs(index - degree_index), index)
            for index in nearby
        )

        if ranked[0][0] != ranked[1][0]:
            return ranked[0][1]

        return None

    if len(college_indexes) == 1:
        return college_indexes[0]

    return None


def _is_other_degree_line(
    line: str,
    index: int,
    degree_index: int,
) -> bool:
    return (
        index != degree_index
        and _DEGREE_PATTERN.search(line) is not None
    )


def _year_belongs_to_earlier_entry(
    lines: list[str],
    index: int,
    degree_index: int,
) -> bool:
    if not _is_year_only_line(lines[index]) or index == 0:
        return False

    previous = lines[index - 1]

    if _is_secondary_school_line(previous):
        return True

    return _is_other_degree_line(
        previous,
        index - 1,
        degree_index,
    )


def _entry_line_indexes(
    lines: list[str],
    degree_index: int,
    chosen_college_index: int | None,
    college_indexes: list[int],
) -> set[int]:
    entry_indexes = {degree_index}

    if chosen_college_index is None:
        for index in range(
            degree_index + 1,
            min(len(lines), degree_index + 3),
        ):
            if (
                _is_secondary_school_line(lines[index])
                or _is_college_line(lines[index])
                or _is_other_degree_line(
                    lines[index], index, degree_index
                )
            ):
                break

            entry_indexes.add(index)

        for index in range(
            degree_index - 1,
            max(-1, degree_index - 3),
            -1,
        ):
            if (
                _is_secondary_school_line(lines[index])
                or _is_college_line(lines[index])
                or _is_other_degree_line(
                    lines[index], index, degree_index
                )
                or _year_belongs_to_earlier_entry(
                    lines, index, degree_index
                )
            ):
                break

            entry_indexes.add(index)

        return entry_indexes

    start = min(degree_index, chosen_college_index)
    end = max(degree_index, chosen_college_index)
    entry_indexes.update(range(start, end + 1))

    for index in range(
        end + 1,
        min(len(lines), end + 3),
    ):
        if _is_secondary_school_line(lines[index]):
            break

        if _is_other_degree_line(lines[index], index, degree_index):
            break

        if index in college_indexes and index != chosen_college_index:
            break

        entry_indexes.add(index)

    for index in range(
        start - 1,
        max(-1, start - 3),
        -1,
    ):
        if _is_secondary_school_line(lines[index]):
            break

        if _is_other_degree_line(lines[index], index, degree_index):
            break

        if index in college_indexes and index != chosen_college_index:
            break

        if _year_belongs_to_earlier_entry(lines, index, degree_index):
            break

        entry_indexes.add(index)

    return entry_indexes


def _entry_graduation_year(
    lines: list[str],
    degree_index: int,
    chosen_college_index: int | None,
    college_indexes: list[int],
) -> int | None:
    entry_indexes = _entry_line_indexes(
        lines,
        degree_index,
        chosen_college_index,
        college_indexes,
    )

    entry_years: list[int] = []

    for index in sorted(entry_indexes):
        line = lines[index]

        if _is_secondary_school_line(line):
            continue

        if _year_belongs_to_earlier_entry(
            lines, index, degree_index
        ):
            continue

        entry_years.extend(_years_on_line(line))

    unique_years = set(entry_years)

    if len(unique_years) == 1:
        return entry_years[0]

    if not entry_years:
        return None

    anchored_years: list[int] = []

    for index in (degree_index, chosen_college_index):
        if index is None:
            continue

        anchored_years.extend(_years_on_line(lines[index]))

    if len(set(anchored_years)) == 1:
        return anchored_years[0]

    return None


def _select_degree_index(
    lines: list[str],
    candidate_degrees: list[int],
    college_indexes: list[int],
) -> int | None:
    if not candidate_degrees:
        return None

    if len(candidate_degrees) == 1:
        return candidate_degrees[0]

    dated: list[tuple[int, int]] = []

    for index in candidate_degrees:
        college_index = _choose_college_index(
            index,
            college_indexes,
        )

        year = _entry_graduation_year(
            lines,
            index,
            college_index,
            college_indexes,
        )

        if year is not None:
            dated.append((index, year))

    if not dated:
        return None

    latest_year = max(year for _, year in dated)

    winners = [
        index for index, year in dated
        if year == latest_year
    ]

    if len(winners) == 1:
        return winners[0]

    return None


def _academic_from_lines(lines: list[str]) -> dict:
    """Extract college, degree, branch and graduation year."""

    academic: dict = {}

    if not lines:
        return academic

    bachelor_indexes = [
        index for index, line in enumerate(lines)
        if _BACHELOR_PATTERN.search(line)
    ]

    degree_indexes = [
        index for index, line in enumerate(lines)
        if _DEGREE_PATTERN.search(line)
    ]

    if not degree_indexes:
        return academic

    college_indexes = [
        index for index, line in enumerate(lines)
        if _is_college_line(line)
    ]

    candidate_degrees = bachelor_indexes or degree_indexes

    degree_index = _select_degree_index(
        lines,
        candidate_degrees,
        college_indexes,
    )

    if degree_index is None:
        return academic

    degree_line = lines[degree_index]
    cleaned_degree = _degree_text_from_line(degree_line)

    if cleaned_degree:
        academic["degree"] = cleaned_degree

    branch_match = re.search(r"\(([^)]+)\)", degree_line)

    if branch_match and branch_match.group(1).strip():
        academic["branch"] = branch_match.group(1).strip()[:150]

    chosen_college_index = _choose_college_index(
        degree_index,
        college_indexes,
    )

    if chosen_college_index is not None:
        college_name = _college_name_from_line(
            lines[chosen_college_index]
        )

        if college_name:
            academic["college_name"] = college_name

    if "branch" not in academic:
        search_from = degree_index
        search_to = degree_index

        if chosen_college_index is not None:
            search_from = min(degree_index, chosen_college_index)
            search_to = max(degree_index, chosen_college_index)

        for line in lines[search_from:search_to + 1]:
            labeled_branch = re.search(
                r"(?i)^\s*(?:branch|specialization|specialisation|stream)"
                r"\s*[:\-]\s*(.+)$",
                line,
            )

            if labeled_branch and labeled_branch.group(1).strip():
                academic["branch"] = labeled_branch.group(1).strip()[:150]
                break

    entry_indexes = _entry_line_indexes(
        lines,
        degree_index,
        chosen_college_index,
        college_indexes,
    )

    entry_lines = [
        lines[index]
        for index in sorted(entry_indexes)
        if not _is_secondary_school_line(lines[index])
    ]

    graduation_year = _entry_graduation_year(
        lines,
        degree_index,
        chosen_college_index,
        college_indexes,
    )

    if graduation_year is not None:
        academic["graduation_year"] = graduation_year

    cgpa_values = _cgpa_values(entry_lines)

    if len(set(cgpa_values)) == 1:
        academic["cgpa"] = str(cgpa_values[0])

    elif not cgpa_values:
        section_cgpas = _cgpa_values(
            [
                line for line in lines
                if not _is_secondary_school_line(line)
            ]
        )

        if len(set(section_cgpas)) == 1:
            academic["cgpa"] = str(section_cgpas[0])

    return academic


# --------------------------------------------------
# Main suggestion extraction
# --------------------------------------------------

def extract_resume_suggestions(text: str) -> dict:
    personal = {}
    academic = {}
    warnings = []

    # Phone number
    phone_match = re.search(
        r"(?<!\d)(?:\+?\d[\d\s().-]{7,17}\d)(?!\d)",
        text,
    )

    if phone_match:
        phone = re.sub(r"[^\d+]", "", phone_match.group())

        if 7 <= len(re.sub(r"\D", "", phone)) <= 15:
            personal["phone"] = phone

    # LinkedIn URL
    linkedin = re.search(
        r"(?:https?://)?(?:www\.)?linkedin\.com/[^\s,;|]+",
        text,
        re.IGNORECASE,
    )

    if linkedin:
        value = linkedin.group().rstrip(".)]")

        if not value.startswith(("http://", "https://")):
            value = "https://" + value

        personal["linkedin_url"] = value

    # GitHub URL
    github = re.search(
        r"(?:https?://)?(?:www\.)?github\.com/[^\s,;|]+",
        text,
        re.IGNORECASE,
    )

    if github:
        value = github.group().rstrip(".)]")

        if not value.startswith(("http://", "https://")):
            value = "https://" + value

        personal["github_url"] = value

    # Portfolio URL
    portfolio = re.search(
        r"https?://[^\s,;|]+",
        text,
        re.IGNORECASE,
    )

    if portfolio:
        value = portfolio.group().rstrip(".)]")

        if (
            "linkedin.com" not in value.lower()
            and "github.com" not in value.lower()
        ):
            personal["portfolio_url"] = value

    # City and state
    location_match = re.search(
        r"\b([A-Za-z][A-Za-z .'-]{1,40}),\s*"
        r"(Karnataka|Kerala|Tamil Nadu|Maharashtra|"
        r"Delhi|Telangana|Andhra Pradesh|Goa)\b",
        text,
        re.IGNORECASE,
    )

    if location_match:
        personal["city"] = location_match.group(1).strip()
        personal["state"] = location_match.group(2).strip()

    # Career objective / summary
    summary = (
        _get_section(text, r"career objective")
        or _get_section(text, r"professional summary|summary")
    )

    if summary:
        personal["summary"] = summary[:1500]

    # Academic information
    education_text = _get_section(text, _EDUCATION_HEADING)
    education_lines = _normalise_lines(education_text or text)

    academic.update(_academic_from_lines(education_lines))

    percentage_source = education_text or text

    def find_percentage(labels: str):
        pattern = re.compile(
            rf"(?is)(?:{labels}).{{0,100}}?"
            rf"(\d{{1,3}}(?:\.\d{{1,2}})?)\s*%"
        )

        match = pattern.search(percentage_source)

        if match:
            value = float(match.group(1))

            if 0 <= value <= 100:
                return str(value)

        return None

    tenth = find_percentage(
        r"10th|tenth|class\s*X|SSLC"
    )

    if tenth:
        academic["tenth_percentage"] = tenth

    twelfth = find_percentage(
        r"12th|twelfth|class\s*XII|PUC|HSC"
    )

    if twelfth:
        academic["twelfth_percentage"] = twelfth

    # Skills
    skills = _extract_skills(text)

    # Warnings
    if not personal:
        warnings.append(
            "No reliable personal details were detected."
        )

    if not academic:
        warnings.append(
            "No reliable academic details were detected."
        )

    if not skills:
        warnings.append(
            "No recognised skills were detected."
        )

    return {
        "suggestions": {
            "personal": personal or None,
            "academic": academic or None,
            "skills": skills,
        },
        "warnings": warnings,
    }


# --------------------------------------------------
# Skills extraction
# --------------------------------------------------

def _extract_skills(text: str) -> list[str]:
    skills_section = _get_section(
        text,
        r"technical\s+(?:and|&)\s+non-technical\s+skills|"
        r"technical skills|skills|technical expertise|technologies",
    )

    if not skills_section:
        return []

    skill_patterns = {
        "Python": [r"\bPython\b"],
        "Java": [r"\bJava\b"],
        "C++": [r"\bC\+\+\b"],
        "JavaScript": [r"\bJavaScript\b"],
        "TypeScript": [r"\bTypeScript\b"],
        "SQL": [r"\bSQL\b"],
        "HTML": [r"\bHTML\b"],
        "CSS": [r"\bCSS\b"],
        "React": [r"\bReact\b"],
        "Angular": [r"\bAngular\b"],
        "Node.js": [r"\bNode\.js\b"],
        "FastAPI": [r"\bFastAPI\b"],
        "Django": [r"\bDjango\b"],
        "Flask": [r"\bFlask\b"],
        "Spring Boot": [r"\bSpring\s+Boot\b"],
        "Spring Data JPA": [r"\bSpring\s+Data\s+JPA\b"],
        "PostgreSQL": [r"\bPostgreSQL\b"],
        "MySQL": [r"\bMySQL\b"],
        "MongoDB": [r"\bMongoDB\b"],
        "Power BI": [r"\bPower\s*BI\b"],
        "Tableau": [r"\bTableau\b"],
        "Excel": [r"\bExcel\b"],
        "DAX": [r"\bDAX\b"],
        "Pandas": [r"\bPandas\b"],
        "NumPy": [r"\bNumPy\b"],
        "Scikit-learn": [r"\bScikit[\s-]?learn\b"],
        "TensorFlow": [r"\bTensorFlow\b"],
        "PyTorch": [r"\bPyTorch\b"],
        "Machine Learning": [r"\bMachine\s+Learning\b"],
        "Deep Learning": [r"\bDeep\s+Learning\b"],
        "Data Analysis": [r"\bData\s+Analysis\b"],
        "Data Science": [r"\bData\s+Science\b"],
        "EDA": [
            r"\bEDA\b",
            r"\bExploratory\s+Data\s+Analysis\b",
        ],
        "Data Cleaning": [r"\bData\s+Cleaning\b"],
        "Statistical Analysis": [r"\bStatistical\s+Analysis\b"],
        "Git": [r"\bGit\b"],
        "GitHub": [r"\bGitHub\b"],
        "Docker": [r"\bDocker\b"],
        "Linux": [r"\bLinux\b"],
        "Ubuntu": [r"\bUbuntu\b"],
        "VS Code": [r"\bVS\s+Code\b"],
        "Jupyter Notebook": [r"\bJupyter\s+Notebook\b"],
        "pytest": [r"\bpytest\b"],
        "REST APIs": [r"\bREST\s+APIs?\b"],
        "API Development": [r"\bAPI\s+Development\b"],
        "Database Integration": [r"\bDatabase\s+Integration\b"],
        "Unit Testing": [r"\bUnit\s+Testing\b"],
        "Debugging": [r"\bDebugging\b"],
        "Exception Handling": [r"\bException\s+Handling\b"],
        "OOP": [
            r"\bOOP\b",
            r"\bObject[\s-]Oriented\s+Programming\b",
        ],
        "DBMS": [r"\bDBMS\b"],
        "CRUD": [r"\bCRUD\b"],
        "DSA": [
            r"\bDSA\b",
            r"\bData\s+Structures\s+and\s+Algorithms\b",
        ],
        "Figma": [r"\bFigma\b"],
        "Maths for Data Science": [
            r"\bMaths\s+for\s+Data\s+Science\b",
        ],
    }

    detected = []

    for skill, patterns in skill_patterns.items():
        if any(
            re.search(pattern, skills_section, re.IGNORECASE)
            for pattern in patterns
        ):
            detected.append(skill)

    return detected
