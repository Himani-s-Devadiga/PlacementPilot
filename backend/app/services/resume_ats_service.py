import re


def analyse_resume(text: str) -> dict:
    """
    Rule-based ATS analysis.
    Returns an overall score, category scores and improvement suggestions.
    """

    if not text or not text.strip():
        raise ValueError("Resume text is empty.")

    content = text.lower()
    suggestions = []

    # 1. Contact information (20 points)
    contact_score = 0

    if re.search(r"\b[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}\b", text):
        contact_score += 8
    else:
        suggestions.append("Add a professional email address.")

    if re.search(r"\b(?:\+?\d[\d\s()-]{7,}\d)\b", text):
        contact_score += 8
    else:
        suggestions.append("Add a valid contact number.")

    if "linkedin.com" in content:
        contact_score += 2
    else:
        suggestions.append("Consider adding your LinkedIn profile.")

    if "github.com" in content or "portfolio" in content:
        contact_score += 2
    else:
        suggestions.append("Add a GitHub or portfolio link if relevant.")

    # 2. Resume sections (25 points)
    section_score = 0

    sections = {
        "Education": ["education", "academic"],
        "Skills": ["skills", "technical skills"],
        "Projects": ["projects", "project experience"],
        "Experience": ["experience", "internship", "employment"],
        "Achievements": ["achievements", "certifications", "awards"],
    }

    for section, keywords in sections.items():
        if any(keyword in content for keyword in keywords):
            section_score += 5
        else:
            suggestions.append(f"Consider adding a {section} section.")

    # 3. Relevant skills (20 points)
    skill_keywords = [
        "python", "java", "sql", "javascript", "react",
        "machine learning", "data analysis", "excel",
        "power bi", "tableau", "communication",
        "problem solving", "html", "css", "git",
        "statistics", "pandas", "numpy", "c++", "cloud"
    ]

    matched_skills = [
        skill for skill in skill_keywords
        if re.search(r"\b" + re.escape(skill) + r"\b", content)
    ]

    skill_score = min(len(matched_skills), 10) * 2

    if len(matched_skills) < 5:
        suggestions.append(
            "Include more relevant technical and professional skills "
            "that genuinely match your experience."
        )

    # 4. Readability and structure (20 points)
    readability_score = 0

    word_count = len(re.findall(r"\b\w+\b", text))

    if word_count >= 150:
        readability_score += 8
    else:
        suggestions.append("Add more relevant details to your resume.")

    if word_count <= 1000:
        readability_score += 4
    else:
        suggestions.append("Consider making your resume more concise.")

    if re.search(r"\b(bullet|responsibilities|developed|created|analysed|analyzed)\b", content):
        readability_score += 4
    else:
        suggestions.append(
            "Use clear bullet points and action verbs to describe your work."
        )

    if re.search(r"\b\d+%|\b\d+\s*(users|projects|clients|months)\b", content):
        readability_score += 4
    else:
        suggestions.append(
            "Add measurable achievements where possible, using genuine figures."
        )

    # 5. Professional profile (15 points)
    profile_score = 0

    if re.search(r"\b(summary|objective|profile|about me)\b", content):
        profile_score += 5
    else:
        suggestions.append("Add a short professional summary or career objective.")

    if re.search(r"\b(developed|built|designed|implemented|analysed|analyzed|managed)\b", content):
        profile_score += 5
    else:
        suggestions.append("Describe your contributions using clear action verbs.")

    if re.search(r"\b(certification|certified|course|training)\b", content):
        profile_score += 5
    else:
        suggestions.append("Include relevant certifications or training, if available.")

    total_score = (
        contact_score
        + section_score
        + skill_score
        + readability_score
        + profile_score
    )

    if total_score >= 80:
        rating = "Excellent"
    elif total_score >= 60:
        rating = "Good"
    elif total_score >= 40:
        rating = "Needs Improvement"
    else:
        rating = "Needs Significant Improvement"

    return {
        "overall_score": total_score,
        "rating": rating,
        "category_scores": {
            "contact_information": contact_score,
            "resume_sections": section_score,
            "skills": skill_score,
            "readability": readability_score,
            "professional_profile": profile_score,
        },
        "matched_skills": matched_skills,
        "suggestions": suggestions,
        "word_count": word_count,
    }