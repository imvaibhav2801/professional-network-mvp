import json
import re
import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.config import settings
from app.db import get_db
from app.models import Profile, User

router = APIRouter(prefix="/ai", tags=["Crosslore AI"])

class DiscoverRequest(BaseModel):
    goal: str = Field(min_length=5, max_length=500)
    limit: int = Field(default=8, ge=1, le=20)

class IntroRequest(BaseModel):
    recipient_profile_id: int
    purpose: str = Field(min_length=5, max_length=500)
    tone: str = Field(default="warm and professional", max_length=80)

def unpack(profile: Profile) -> dict:
    return {
        "id": profile.id, "user_id": profile.user_id, "display_name": profile.display_name,
        "headline": profile.headline, "industry": profile.industry, "role": profile.role,
        "location": profile.location, "skills": json.loads(profile.skills or "[]"),
        "interests": json.loads(profile.interests or "[]"),
        "goals": json.loads(profile.collaboration_goals or "[]"), "about": profile.about,
    }

async def gemini_json(prompt: str):
    if not settings.gemini_api_key:
        return None
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={settings.gemini_api_key}"
    payload = {"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"temperature":0.3,"responseMimeType":"application/json"}}
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            raw = response.json()["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(raw)
    except Exception:
        return None

@router.post("/discover")
async def ai_discover(payload: DiscoverRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    mine = db.scalar(select(Profile).where(Profile.user_id == user.id))
    if not mine:
        raise HTTPException(400, "Complete your profile first.")
    blocked = set()
    from app.models import Block
    blocked.update(db.scalars(select(Block.blocked_id).where(Block.blocker_id == user.id)).all())
    blocked.update(db.scalars(select(Block.blocker_id).where(Block.blocked_id == user.id)).all())
    candidates = [unpack(p) for p in db.scalars(select(Profile).where(Profile.user_id != user.id)).all() if p.user_id not in blocked]
    if not candidates:
        return {"mode":"profile-matching","results":[],"message":"Invite more professionals to build your Crosslore network."}

    prompt = (
        "You are Crosslore's professional networking matchmaker. Match people for genuine knowledge exchange, "
        "mentorship or collaboration, not job recruitment. Use only evidence in the supplied profiles. "
        "Return JSON exactly as {\"matches\":[{\"profile_id\": integer, \"score\": integer 0-100, \"reason\": string}]}. "
        "Only include relevant people, maximum " + str(payload.limit) + ". User profile: " +
        json.dumps(unpack(mine), ensure_ascii=False) + ". User goal: " + payload.goal +
        ". Candidate profiles: " + json.dumps(candidates, ensure_ascii=False)
    )
    ai_result = await gemini_json(prompt)
    by_id = {p["id"]: p for p in candidates}
    if isinstance(ai_result, dict) and isinstance(ai_result.get("matches"), list):
        results = []
        for match in ai_result["matches"]:
            person = by_id.get(match.get("profile_id"))
            if person:
                results.append({**person, "match_score":max(0,min(100,int(match.get("score",50)))),"match_reason":str(match.get("reason","Relevant to your stated goal."))[:400]})
        results.sort(key=lambda x:x["match_score"], reverse=True)
        return {"mode":"gemini-ai" if settings.gemini_api_key else "profile-matching","results":results[:payload.limit]}

    # Useful no-key fallback: transparent lexical relevance, not represented as an LLM.
    terms = set(re.findall(r"[a-z0-9+#.-]{2,}", payload.goal.lower()))
    results = []
    for person in candidates:
        fields = [person["industry"],person["role"],person["headline"],person["about"],*person["skills"],*person["interests"],*person["goals"]]
        haystack = " ".join(fields).lower()
        hits = sorted(t for t in terms if t in haystack)
        score = min(95, round(100*len(hits)/max(5,len(terms))))
        if score:
            results.append({**person,"match_score":score,"match_reason":"Relevant profile terms: "+", ".join(hits[:5])})
    results.sort(key=lambda x:x["match_score"], reverse=True)
    return {"mode":"keyword-fallback","results":results[:payload.limit],"message":"Add GEMINI_API_KEY to Render to enable generative AI matching."}

@router.post("/introduction")
async def draft_introduction(payload: IntroRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    mine = db.scalar(select(Profile).where(Profile.user_id == user.id))
    other = db.get(Profile, payload.recipient_profile_id)
    if not mine or not other:
        raise HTTPException(404, "Your profile or the selected professional was not found.")
    prompt = ("Write a concise, genuine first connection message (60-90 words) for Crosslore. "
              "Do not claim a relationship or experience not present in these profiles. "
              "Mention a specific credible overlap or complementary perspective and end with a low-pressure question. "
              "Tone: "+payload.tone+". Purpose: "+payload.purpose+". Sender: "+json.dumps(unpack(mine))+
              ". Recipient: "+json.dumps(unpack(other))+". Return JSON {\"message\": string}.")
    result = await gemini_json(prompt)
    if isinstance(result, dict) and isinstance(result.get("message"), str):
        return {"mode":"gemini-ai","message":result["message"]}
    overlap = sorted(set(x.lower() for x in json.loads(mine.interests or "[]")) & set(x.lower() for x in json.loads(other.interests or "[]")))
    shared = ", ".join(overlap[:2]) if overlap else "our different professional perspectives"
    return {"mode":"template-fallback","message":f"Hi {other.display_name}, I came across your profile and was interested in your work in {other.industry or other.role}. I'm exploring {payload.purpose}. I thought {shared} could make for an interesting exchange of ideas. Would you be open to connecting?"}


class ProfileReviewRequest(BaseModel):
    pass

@router.post("/profile-review")
async def review_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(Profile).where(Profile.user_id == user.id))
    if not profile:
        raise HTTPException(400, "Complete your profile first.")
    person = unpack(profile)
    prompt = (
        "You are a thoughtful professional profile coach for Crosslore, a platform for cross-industry "
        "knowledge exchange and collaboration. Review this profile. Never invent credentials, employers, "
        "achievements, years of experience, or skills. Return valid JSON with keys: "
        "summary (string), strengths (array of 2-4 strings), improvements (array of 2-4 strings), "
        "suggested_headline (string <=160 chars), suggested_about (string <=2000 chars), "
        "suggested_skills (array of strings, only skills supported or clearly implied by profile; "
        "do not add speculative skills). Make suggestions specific, credible and authentic. "
        "If information is missing, use placeholders or explain what the person should add rather "
        "than fabricate it. Profile: " + json.dumps(person, ensure_ascii=False)
    )
    result = await gemini_json(prompt)
    if isinstance(result, dict):
        result["mode"] = "gemini-ai"
        result["profile_id"] = profile.id
        return result

    strengths = []
    improvements = []
    if profile.headline.strip(): strengths.append("You have a professional headline that gives visitors a quick introduction.")
    else: improvements.append("Add a concise headline describing your current focus and the perspective you bring.")
    if profile.about.strip(): strengths.append("Your About section gives people context beyond your job title.")
    else: improvements.append("Write a short About section covering your background, interests and what you hope to exchange with others.")
    skills = json.loads(profile.skills or "[]")
    interests = json.loads(profile.interests or "[]")
    goals = json.loads(profile.collaboration_goals or "[]")
    if skills: strengths.append("Your listed skills help others understand what you can contribute.")
    else: improvements.append("Add a few concrete skills or areas of expertise.")
    if interests and goals: strengths.append("Your interests and collaboration goals help make relevant introductions.")
    elif not interests: improvements.append("Add interests or topics you would like to explore.")
    elif not goals: improvements.append("Select the kinds of connections or collaborations you are looking for.")
    suggested_headline = profile.headline.strip() or f"{profile.role or 'Professional'} exploring {profile.industry or 'new ideas'}"
    suggested_about = profile.about.strip() or (
        f"I'm currently working as a {profile.role or 'professional'} in {profile.industry or 'my field'}. "
        f"I'm interested in {', '.join(interests[:4]) if interests else 'learning from different perspectives'}"
        f" and hope to {', '.join(goals[:3]).lower() if goals else 'connect, learn and collaborate'}."
    )
    return {
        "mode": "profile-coach-fallback",
        "profile_id": profile.id,
        "summary": "Your profile is a starting point. A few specific details can make it easier for the right people to understand how to connect with you.",
        "strengths": strengths or ["Your profile has a foundation to build on."],
        "improvements": improvements or ["Add one or two specific examples of your work, learning or interests to make your profile more distinctive."],
        "suggested_headline": suggested_headline[:160],
        "suggested_about": suggested_about[:2000],
        "suggested_skills": skills
    }

class CollaborationPlanRequest(BaseModel):
    partner_profile_id: int
    idea: str = Field(min_length=5, max_length=1000)
    outcome: str = Field(default="A small pilot project", max_length=300)

@router.post("/collaboration-plan")
async def collaboration_plan(payload: CollaborationPlanRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    mine = db.scalar(select(Profile).where(Profile.user_id == user.id))
    other = db.get(Profile, payload.partner_profile_id)
    if not mine or not other:
        raise HTTPException(404, "Your profile or the selected professional was not found.")
    if other.user_id == user.id:
        raise HTTPException(400, "Choose another professional to plan a collaboration.")
    from app.models import Block
    blocked = db.scalar(select(Block.id).where(
        ((Block.blocker_id == user.id) & (Block.blocked_id == other.user_id)) |
        ((Block.blocker_id == other.user_id) & (Block.blocked_id == user.id))
    ))
    if blocked:
        raise HTTPException(404, "This professional is unavailable.")
    prompt = (
        "You are Crosslore's collaboration facilitator. Create a realistic, low-pressure collaboration plan "
        "for two professionals from potentially different fields. Use only supplied profile facts; never invent "
        "credentials, resources, commitments or availability. Avoid recruitment. Keep it practical and consent-based. "
        "Return JSON with keys: title (string), shared_value (string), concept (string), roles (array of 2-4 "
        "strings describing possible contributions, not assigned commitments), first_steps (array of 3-5 "
        "small actions), opening_message (string, 50-90 words addressed to the partner). "
        "Idea: " + payload.idea + ". Desired outcome: " + payload.outcome +
        ". Initiator: " + json.dumps(unpack(mine), ensure_ascii=False) +
        ". Potential partner: " + json.dumps(unpack(other), ensure_ascii=False)
    )
    result = await gemini_json(prompt)
    if isinstance(result, dict) and all(k in result for k in ("title", "shared_value", "concept", "roles", "first_steps", "opening_message")):
        return {**result, "mode": "gemini-ai"}
    mine_data, other_data = unpack(mine), unpack(other)
    mine_topics = set(x.lower() for x in mine_data["skills"] + mine_data["interests"])
    other_topics = set(x.lower() for x in other_data["skills"] + other_data["interests"])
    overlap = sorted(mine_topics & other_topics)
    shared = ", ".join(overlap[:3]) if overlap else "your complementary professional perspectives"
    return {
        "mode": "profile-based-fallback",
        "title": "A first exploration: " + (payload.outcome[:90] or "shared learning"),
        "shared_value": "A possible starting point is " + shared + ". Treat this as a hypothesis to validate together.",
        "concept": payload.idea,
        "roles": [
            f"{mine_data['display_name']}: bring perspective from {mine_data['role'] or mine_data['industry'] or 'your field'} and help define the problem.",
            f"{other_data['display_name']}: contribute perspective from {other_data['role'] or other_data['industry'] or 'their field'} and challenge assumptions.",
            "Together: agree on scope, ownership and what success would look like before committing."
        ],
        "first_steps": [
            "Send a short, personal note asking whether the idea interests them.",
            "Have a 20-minute exploratory conversation and compare expectations.",
            "Choose one small, time-boxed experiment.",
            "Agree on responsibilities and a check-in before starting."
        ],
        "opening_message": f"Hi {other_data['display_name']}, I was looking at your work and wondered whether our perspectives could connect around {payload.idea}. I'm exploring this with an aim of {payload.outcome.lower()}. Would you be open to a short conversation to see if there's a useful overlap?",
    }


class PerspectiveLabRequest(BaseModel):
    challenge: str = Field(min_length=10, max_length=1200)
    field: str = Field(default="Any industry", max_length=100)

@router.post("/perspective-lab")
async def perspective_lab(payload: PerspectiveLabRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(Profile).where(Profile.user_id == user.id))
    if not profile:
        raise HTTPException(400, "Complete your profile first.")
    person = unpack(profile)
    prompt = (
        "You are Crosslore Perspective Lab, an interdisciplinary problem-solving facilitator. "
        "Help the user see a challenge through genuinely different industry lenses. Do not give generic advice, "
        "do not invent facts, and do not frame this as recruitment. Return valid JSON with keys: "
        "reframe (string, insightful restatement), lenses (array of exactly 4 objects with industry, perspective, "
        "practical_experiment), people_to_meet (array of 3 objects with expertise, why_they_help, question_to_ask), "
        "next_move (string, one concrete action). Keep every item specific to the challenge. "
        "Challenge: " + payload.challenge + ". Preferred lens: " + payload.field +
        ". User context: " + json.dumps(person, ensure_ascii=False)
    )
    result = await gemini_json(prompt)
    if isinstance(result, dict) and all(k in result for k in ("reframe", "lenses", "people_to_meet", "next_move")):
        return {**result, "mode": "gemini-ai"}
    return {
        "mode": "guided-fallback",
        "reframe": "Treat this as a system-design challenge: understand the people involved, the incentives shaping behaviour, and the smallest change that could improve the outcome.",
        "lenses": [
            {"industry": "Product design", "perspective": "Start with the people experiencing the problem. Map their journey and identify the moment where friction is highest.", "practical_experiment": "Interview five people who experience the problem and sketch the current journey."},
            {"industry": "Operations", "perspective": "Look for hand-offs, bottlenecks and repeated work that make the problem harder to solve.", "practical_experiment": "Map the process from start to finish and measure where delays or errors appear."},
            {"industry": "Behavioural science", "perspective": "Consider habits, trust, incentives and the small decisions that shape how people respond.", "practical_experiment": "Test two different ways of explaining or presenting the proposed change."},
            {"industry": "Data and research", "perspective": "Separate assumptions from evidence and define what a meaningful improvement would look like.", "practical_experiment": "Choose one measurable signal and collect a small baseline before changing anything."}
        ],
        "people_to_meet": [
            {"expertise": "A service or product designer", "why_they_help": "Can help reveal user needs and turn them into a clearer experience.", "question_to_ask": "Where do you think people experience the most friction?"},
            {"expertise": "An operations specialist", "why_they_help": "Can identify process constraints and practical implementation risks.", "question_to_ask": "What hidden hand-offs or bottlenecks might we be missing?"},
            {"expertise": "A researcher or data analyst", "why_they_help": "Can help validate assumptions and define evidence of progress.", "question_to_ask": "What is the smallest useful test that could challenge our assumptions?"}
        ],
        "next_move": "Write down the one assumption that would make or break your idea, then speak to three people who can challenge it."
    }


class CareerPlanRequest(BaseModel):
    target: str = Field(min_length=3, max_length=240)
    time_horizon: str = Field(default="6 months", max_length=40)
    constraints: str = Field(default="", max_length=1000)

@router.post("/career-plan")
async def career_plan(payload: CareerPlanRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(Profile).where(Profile.user_id == user.id))
    if not profile:
        raise HTTPException(400, "Complete your profile first.")
    person = unpack(profile)
    prompt = (
        "You are Crosslore Career Navigator. Give grounded, practical career exploration guidance, not guarantees. "
        "Do not invent qualifications or promise jobs, salary, admission or outcomes. Use profile evidence and clearly "
        "label assumptions. Return JSON with keys: direction (string), fit_rationale (array of 3 strings), "
        "skill_gaps (array of objects {skill, why_it_matters, priority}), "
        "action_plan (array of exactly 5 objects {period, action, evidence_of_progress}), "
        "portfolio_ideas (array of 3 strings), people_to_connect_with (array of 3 objects {profile_type, reason, question}), "
        "risks_and_alternatives (array of 2 strings). "
        "Target: " + payload.target + ". Time horizon: " + payload.time_horizon +
        ". Constraints: " + payload.constraints + ". Profile: " + json.dumps(person, ensure_ascii=False)
    )
    result = await gemini_json(prompt)
    if isinstance(result, dict) and all(k in result for k in ("direction", "fit_rationale", "skill_gaps", "action_plan", "portfolio_ideas", "people_to_connect_with", "risks_and_alternatives")):
        return {**result, "mode": "gemini-ai", "disclaimer": "Use this as a planning aid, not a guarantee or a substitute for advice from people working in the field."}
    skills = person["skills"]
    return {
        "mode": "guided-fallback",
        "direction": "Build evidence for the target through a focused learning-and-project cycle.",
        "fit_rationale": [
            "Your current profile provides a starting point, but career fit should be tested through real projects and conversations.",
            "A clear target makes it easier to prioritise skills instead of collecting unrelated courses.",
            "A small public portfolio can help others assess your work more concretely."
        ],
        "skill_gaps": [
            {"skill": "Target-role fundamentals", "why_it_matters": "Identify the core capabilities commonly used in the work you want to do.", "priority": "High"},
            {"skill": "Applied project experience", "why_it_matters": "Demonstrate that you can use those capabilities to solve a real problem.", "priority": "High"},
            {"skill": "Communication and documentation", "why_it_matters": "Make your decisions, process and outcomes understandable to others.", "priority": "Medium"}
        ],
        "action_plan": [
            {"period": "Week 1", "action": "Review 10 credible role or project descriptions and list recurring requirements.", "evidence_of_progress": "A prioritised list of 5-7 capabilities."},
            {"period": "Weeks 2-3", "action": "Choose one learning resource for the two highest-priority gaps.", "evidence_of_progress": "Notes and small exercises showing understanding."},
            {"period": "Weeks 4-6", "action": "Build a small project related to the target field.", "evidence_of_progress": "A working demo, repository or documented case study."},
            {"period": "Weeks 7-8", "action": "Ask two practitioners for specific feedback and revise the project.", "evidence_of_progress": "Feedback notes and a visible iteration."},
            {"period": payload.time_horizon, "action": "Publish the project and have focused conversations with relevant professionals.", "evidence_of_progress": "A portfolio entry and informed next-step decision."}
        ],
        "portfolio_ideas": [
            "A practical project that solves a narrowly defined problem in the target field.",
            "A short case study documenting research, decisions, trade-offs and results.",
            "A collaborative mini-project that demonstrates how you work with others."
        ],
        "people_to_connect_with": [
            {"profile_type": "An early-career practitioner", "reason": "They can share a realistic view of the first steps.", "question": "Which skills mattered most in your first year?"},
            {"profile_type": "A hiring manager or project lead", "reason": "They can explain what credible evidence looks like.", "question": "What would make a beginner's portfolio convincing?"},
            {"profile_type": "A mentor from an adjacent field", "reason": "They can suggest transferable skills and alternative routes.", "question": "Which parts of my current experience could transfer?"}
        ],
        "risks_and_alternatives": [
            "Avoid committing to expensive training before checking whether the target actually requires it.",
            "Treat the time horizon as adjustable; progress depends on your starting point, available time and access to feedback."
        ],
        "profile_skills_considered": skills,
        "disclaimer": "This is a planning aid, not a guarantee or a substitute for advice from people working in the field."
    }


class GrowthRequest(BaseModel):
    refresh_context: bool = True

@router.post("/growth-recommendations")
async def growth_recommendations(payload: GrowthRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Generate profile-aware skill actions and match them to currently listed Crosslore opportunities."""
    from app.models import Event, Opportunity
    profile = db.scalar(select(Profile).where(Profile.user_id == user.id))
    if not profile:
        raise HTTPException(400, "Complete your profile first.")
    person = unpack(profile)
    events = db.scalars(select(Event).order_by(Event.created_at.desc()).limit(100)).all()
    opportunities = db.scalars(select(Opportunity).order_by(Opportunity.created_at.desc()).limit(100)).all()
    event_rows = [
        {"id": row.id, "title": row.title, "description": row.description[:900],
         "topic": row.topic, "location": row.location, "starts_at": row.starts_at}
        for row in events
    ]
    opportunity_rows = [
        {"id": row.id, "title": row.title, "category": row.category,
         "type": row.opportunity_type, "organizer": row.organizer,
         "description": row.description[:900], "eligibility": row.eligibility[:500],
         "location": row.location, "deadline": row.deadline, "apply_url": row.apply_url,
         "verified": row.is_verified}
        for row in opportunities
    ]
    prompt = (
        "You are Crosslore's personal growth coach. Use the member profile and ONLY the supplied live Crosslore "
        "events/opportunities. Give practical, inclusive skill-building advice across any profession or interest. "
        "Do not invent courses, events, deadlines, credentials or URLs. Do not claim a skill is weak without evidence; "
        "frame gaps as possible next steps. Return JSON with keys: summary (string), skill_actions (array of 4 objects "
        "{skill, current_signal, next_step, practice_task, timeframe, priority}), interest_paths (array of 3 objects "
        "{interest, exploration, proof_of_progress}), event_matches (array of objects {id, reason}), "
        "opportunity_matches (array of objects {id, reason}), weekly_focus (string). "
        "Match only clearly relevant listed items; use their numeric IDs exactly. Profile: " +
        json.dumps(person, ensure_ascii=False) + ". Listed events: " +
        json.dumps(event_rows, ensure_ascii=False) + ". Listed opportunities and competitions: " +
        json.dumps(opportunity_rows, ensure_ascii=False)
    )
    result = await gemini_json(prompt)
    event_ids = {row["id"] for row in event_rows}
    opportunity_ids = {row["id"] for row in opportunity_rows}
    if isinstance(result, dict) and all(key in result for key in ("summary", "skill_actions", "interest_paths", "event_matches", "opportunity_matches", "weekly_focus")):
        result["event_matches"] = [
            {**match, "event": next((row for row in event_rows if row["id"] == match.get("id")), None)}
            for match in result.get("event_matches", []) if isinstance(match, dict) and match.get("id") in event_ids
        ]
        result["opportunity_matches"] = [
            {**match, "opportunity": next((row for row in opportunity_rows if row["id"] == match.get("id")), None)}
            for match in result.get("opportunity_matches", []) if isinstance(match, dict) and match.get("id") in opportunity_ids
        ]
        result["mode"] = "gemini-ai"
        result["profile_context"] = {"skills": person["skills"], "interests": person["interests"]}
        return result

    topics = [str(x).strip() for x in person["skills"] + person["interests"] if str(x).strip()]
    actions = []
    for topic in topics[:4]:
        actions.append({
            "skill": topic,
            "current_signal": "You listed this in your Crosslore profile.",
            "next_step": f"Choose one specific sub-skill within {topic} and define a small outcome you can demonstrate.",
            "practice_task": f"Create a short practical exercise or mini-project that applies {topic} to a real problem; document your decisions.",
            "timeframe": "This week",
            "priority": "High" if len(actions) < 2 else "Medium"
        })
    if not actions:
        actions = [{
            "skill": "Profile foundations",
            "current_signal": "Your profile does not yet list specific skills or interests.",
            "next_step": "Add 3-5 skills you can demonstrate and 2-3 interests you want to explore.",
            "practice_task": "For each skill, add one example of where you used it or what you have built.",
            "timeframe": "Today",
            "priority": "High"
        }]
    def relevance(row, words):
        haystack = " ".join(str(v) for v in row.values() if isinstance(v, (str, int))).lower()
        hits = [w for w in words if w.lower() in haystack]
        return hits
    event_matches = []
    for row in event_rows:
        hits = relevance(row, topics)
        if hits:
            event_matches.append({"event": row, "reason": "Related to your listed interests: " + ", ".join(hits[:3])})
    opportunity_matches = []
    for row in opportunity_rows:
        hits = relevance(row, topics)
        if hits:
            opportunity_matches.append({"opportunity": row, "reason": "Related to your listed skills or interests: " + ", ".join(hits[:3])})
    return {
        "mode": "profile-based-fallback",
        "summary": "These suggestions are based on the skills and interests currently saved on your profile. Add more detail to make future recommendations more precise.",
        "skill_actions": actions,
        "interest_paths": [
            {"interest": topic, "exploration": f"Explore one beginner-to-intermediate challenge in {topic}, then ask someone experienced for feedback.", "proof_of_progress": "A finished exercise, project note or public portfolio entry."}
            for topic in topics[:3]
        ] or [{"interest": "Your next area of interest", "exploration": "Add interests to your profile so Crosslore can suggest relevant learning paths.", "proof_of_progress": "A short goal and one completed experiment."}],
        "event_matches": event_matches[:8],
        "opportunity_matches": opportunity_matches[:8],
        "weekly_focus": "Pick one skill, complete one small practical exercise and review the currently listed opportunities again.",
        "profile_context": {"skills": person["skills"], "interests": person["interests"]},
        "message": "Add GEMINI_API_KEY to the backend environment to enable generative recommendations. Profile-based matching is active meanwhile."
    }



class ExploreRequest(BaseModel):
    query: str = Field(min_length=3, max_length=500)
    kinds: list[str] = Field(default_factory=lambda: ["people", "projects", "opportunities", "gigs", "agencies", "institutions", "courses", "communities"], max_length=8)
    limit: int = Field(default=24, ge=1, le=60)


@router.post("/explore")
async def explore_crosslore(payload: ExploreRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Search the Crosslore ecosystem in one place with explainable, privacy-aware relevance."""
    from datetime import date
    from app.models import (
        AgencyProfile, Block, CompanyPage, CourseProvider, Event, GigRequest,
        Group, Institution, LearningCourse, Opportunity, Project,
    )

    blocked = set(db.scalars(select(Block.blocked_id).where(Block.blocker_id == user.id)).all())
    blocked.update(db.scalars(select(Block.blocker_id).where(Block.blocked_id == user.id)).all())

    # Expand the user's natural-language request when Gemini is configured. The
    # deterministic term matcher below remains the safe and transparent fallback.
    terms = set(re.findall(r"[a-z0-9+#.-]{2,}", payload.query.lower()))
    expanded = await gemini_json(
        "Extract up to 12 concise search keywords or phrases from this professional discovery request. "
        "Do not answer the request. Return JSON exactly as {\"terms\":[\"keyword\"]}. "
        "Keep specific skills, industries, roles and intended outcomes. Request: " + payload.query
    )
    if isinstance(expanded, dict) and isinstance(expanded.get("terms"), list):
        for term in expanded["terms"][:12]:
            if isinstance(term, str):
                terms.update(re.findall(r"[a-z0-9+#.-]{2,}", term.lower()))

    if not terms:
        raise HTTPException(400, "Please include a skill, profession, topic or outcome to search for.")

    requested = set(payload.kinds)
    allowed = {"people", "projects", "opportunities", "gigs", "agencies", "institutions", "courses", "communities"}
    requested &= allowed
    results = []

    def add(kind: str, item_id: int, title: str, subtitle: str, description: str, href: str, owner_id: int | None = None, verified: bool | None = None):
        if kind not in requested or (owner_id is not None and owner_id in blocked):
            return
        haystack = " ".join([title or "", subtitle or "", description or ""]).lower()
        hits = sorted(term for term in terms if term in haystack)
        if not hits:
            return
        score = min(99, round(100 * len(hits) / max(4, len(terms))) + (12 if payload.query.lower() in haystack else 0))
        results.append({
            "kind": kind, "id": item_id, "title": (title or "Crosslore member")[:220],
            "subtitle": (subtitle or "")[:240], "description": (description or "")[:420],
            "score": score, "matched_terms": hits[:6],
            "reason": "Matches your search on " + ", ".join(hits[:4]) + ".",
            "href": href, "verified": verified,
        })

    if "people" in requested:
        profiles = db.scalars(select(Profile).where(Profile.user_id != user.id).limit(500)).all()
        for p in profiles:
            try:
                skills = json.loads(p.skills or "[]")
                interests = json.loads(p.interests or "[]")
                goals = json.loads(p.collaboration_goals or "[]")
            except (TypeError, ValueError):
                skills, interests, goals = [], [], []
            add("people", p.id, p.display_name, " · ".join(x for x in [p.headline, p.role, p.industry, p.location] if x),
                " ".join([p.about or "", *map(str, skills), *map(str, interests), *map(str, goals)]),
                f"/profile/{p.id}", p.user_id)

    if "projects" in requested:
        for p in db.scalars(select(Project).where(Project.status == "open").order_by(Project.created_at.desc()).limit(300)).all():
            try: skills = json.loads(p.skills_needed or "[]")
            except (TypeError, ValueError): skills = []
            add("projects", p.id, p.title, "Open collaboration project", " ".join([p.description or "", *map(str, skills)]),
                "/collaboration", p.owner_id)

    if "opportunities" in requested:
        for o in db.scalars(select(Opportunity).order_by(Opportunity.created_at.desc()).limit(300)).all():
            if o.deadline:
                try:
                    if date.fromisoformat(o.deadline[:10]) < date.today(): continue
                except ValueError:
                    pass
            add("opportunities", o.id, o.title, " · ".join(x for x in [o.opportunity_type, o.category, o.organizer, o.location] if x),
                " ".join([o.description or "", o.eligibility or ""]), "/opportunities", o.organizer_id, o.is_verified)

    if "gigs" in requested:
        for g in db.scalars(select(GigRequest).where(GigRequest.status == "open").order_by(GigRequest.created_at.desc()).limit(300)).all():
            add("gigs", g.id, g.title, " · ".join(x for x in [g.category, g.mode, g.location, g.budget] if x),
                g.description or "", "/gigs", g.poster_id)

    if "agencies" in requested:
        rows = db.execute(select(AgencyProfile, CompanyPage).join(CompanyPage, AgencyProfile.company_id == CompanyPage.id).limit(300)).all()
        for a, c in rows:
            try:
                specialisations = json.loads(a.specialisations or "[]")
                services = json.loads(a.services or "[]")
            except (TypeError, ValueError):
                specialisations, services = [], []
            add("agencies", a.id, c.name, " · ".join(x for x in [c.tagline, c.industry, c.location] if x),
                " ".join([c.about or "", *map(str, specialisations), *map(str, services)]), "/agencies", c.owner_id)

    if "institutions" in requested:
        for i in db.scalars(select(Institution).order_by(Institution.created_at.desc()).limit(300)).all():
            add("institutions", i.id, i.name, " · ".join(x for x in [i.institution_type, i.location] if x),
                i.description or "", "/institutions", i.owner_id)

    if "courses" in requested:
        rows = db.execute(select(LearningCourse, CourseProvider).join(CourseProvider, LearningCourse.provider_id == CourseProvider.id)
                          .where(LearningCourse.status == "approved", CourseProvider.status == "approved").limit(300)).all()
        for c, provider in rows:
            try: tags = json.loads(c.tags or "[]")
            except (TypeError, ValueError): tags = []
            add("courses", c.id, c.title, " · ".join(x for x in [c.category, c.level, provider.name] if x),
                " ".join([c.summary or "", *map(str, tags)]), "/learn", provider.owner_id, True)

    if "communities" in requested:
        for g in db.scalars(select(Group).order_by(Group.created_at.desc()).limit(300)).all():
            add("communities", g.id, g.name, g.category, g.description or "", "/groups", g.owner_id)

    results.sort(key=lambda item: (item["score"], item["kind"] == "people"), reverse=True)
    return {
        "mode": "gemini-expanded" if isinstance(expanded, dict) else "explainable-keyword-match",
        "query": payload.query, "expanded_terms": sorted(terms)[:20],
        "total": len(results), "results": results[:payload.limit],
    }
