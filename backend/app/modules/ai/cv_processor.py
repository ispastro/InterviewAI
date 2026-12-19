import json
import re
from typing import Dict, Any
import logging

from app.config import settings
from app.core.exceptions import AIServiceError, ValidationError
from app.modules.llm.gateway import llm_gateway

logger = logging.getLogger(__name__)

CV_ANALYSIS_PROMPT = """You are an expert HR professional analyzing a candidate's CV. Extract structured information for a tailored technical interview.

IMPORTANT: Respond with ONLY valid JSON. No explanations, no markdown, no additional text.

{{{{"candidate_name": "Full name","years_of_experience": 0,"current_role": "Most recent job title","seniority_level": "junior|mid|senior|lead|principal","skills": {{"technical": [],"soft": []}},"experience": [{{"role": "","company": "","duration": "","key_achievements": [],"technologies_used": []}}],"education": [],"projects": [],"certifications": [],"notable_points": [],"potential_gaps": [],"interview_focus_areas": []}}}}

CV TEXT:
{cv_text}"""


def _parse_json_response(content: str) -> dict:
    try:
        return json.loads(content.strip())
    except json.JSONDecodeError:
        if "```" in content:
            start = content.find("```json") + 7 if "```json" in content else content.find("```") + 3
            end = content.find("```", start)
            if end > start:
                return json.loads(content[start:end].strip())
        raise


async def analyze_cv_with_ai(cv_text: str) -> Dict[str, Any]:
    if not cv_text or len(cv_text.strip()) < 50:
        raise ValidationError("CV text is too short for analysis")
    try:
        # Use LLM Gateway for automatic caching and retry logic
        content = await llm_gateway.completion_json(
            prompt=CV_ANALYSIS_PROMPT.format(cv_text=cv_text),
            temperature=0.3,
            max_tokens=settings.GROQ_MAX_TOKENS,
            use_cache=True,
            cache_ttl=7200  # Cache CV analysis for 2 hours
        )
        
        cv_analysis = content

        for field in ["candidate_name", "years_of_experience", "skills", "experience"]:
            if field not in cv_analysis:
                cv_analysis[field] = _get_default(field)
        
        # Convert years_of_experience to int (round up fractional years)
        if "years_of_experience" in cv_analysis:
            try:
                years = cv_analysis["years_of_experience"]
                # Round 0.5 years to 1, 1.5 to 2, etc.
                cv_analysis["years_of_experience"] = int(round(years)) if isinstance(years, (int, float)) else 0
            except (ValueError, TypeError):
                cv_analysis["years_of_experience"] = 0

        if not isinstance(cv_analysis.get("skills"), dict):
            cv_analysis["skills"] = {"technical": [], "soft": []}
        cv_analysis["skills"].setdefault("technical", [])
        cv_analysis["skills"].setdefault("soft", [])

        cv_analysis["_metadata"] = {
            "processed_at": "2024-01-01T00:00:00Z",
            "ai_model": settings.GROQ_MODEL,
            "text_length": len(cv_text),
            "word_count": len(cv_text.split()),
        }
        return cv_analysis

    except (AIServiceError, ValidationError):
        if settings.is_development:
            return _fallback_cv_analysis(cv_text, "AI error")
        raise
    except Exception as e:
        if settings.is_development:
            return _fallback_cv_analysis(cv_text, str(e))
        raise AIServiceError(f"CV analysis failed: {str(e)}")


def _fallback_cv_analysis(cv_text: str, error: str) -> Dict[str, Any]:
    lines = [l.strip() for l in cv_text.splitlines() if l.strip()]
    tech = ["python","javascript","typescript","java","c++","go","rust","fastapi","django","flask","react","next.js","node","postgresql","mysql","redis","docker","kubernetes","aws","azure","gcp"]
    found = [s for s in tech if re.search(rf"\b{re.escape(s)}\b", cv_text.lower())]
    years_match = re.search(r"(\d+)\s*\+?\s*(years?|yrs?)", cv_text.lower())
    years = int(years_match.group(1)) if years_match else 0
    return {
        "candidate_name": lines[0] if lines else "Unknown",
        "years_of_experience": years,
        "current_role": "Software Engineer",
        "seniority_level": "mid" if years >= 3 else "junior",
        "skills": {"technical": found[:12], "soft": ["Communication", "Problem-solving"]},
        "experience": [], "education": [], "projects": [], "certifications": [],
        "notable_points": [], "potential_gaps": [], "interview_focus_areas": ["Technical depth", "Communication"],
        "_metadata": {"processed_at": "2024-01-01T00:00:00Z", "ai_model": f"fallback:{settings.GROQ_MODEL}", "text_length": len(cv_text), "word_count": len(cv_text.split()), "fallback": True, "fallback_reason": error[:300]},
    }


def _get_default(field: str):
    return {"candidate_name": "Unknown", "years_of_experience": 0, "current_role": "Not specified",
            "seniority_level": "junior", "skills": {"technical": [], "soft": []},
            "experience": [], "education": [], "projects": [], "certifications": [],
            "notable_points": [], "potential_gaps": [], "interview_focus_areas": []}.get(field)
