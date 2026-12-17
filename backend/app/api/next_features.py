import json
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.db import get_db
from app.models import Profile, User, Project, Post, Event, MentorshipRequest
from app.api.ai import gemini_json, unpack

router = APIRouter(prefix="/next", tags=["Crosslore Next"])

class CompanionInput(BaseModel):
    message: str = Field(min_length=2, max_length=1500)

class GrowthInput(BaseModel):
    goal: str = Field(min_length=5, max_length=500)
    horizon: str = Field(default="90 days", max_length=40)

class AskExpertInput(BaseModel):
    question: str = Field(min_length=10, max_length=1200)
    field: str = Field(default="Any field", max_length=100)

class SkillExchangeInput(BaseModel):
    offer: str = Field(min_length=2, max_length=300)
    seeking: str = Field(min_length=2, max_length=300)

class MeetingInput(BaseModel):
    purpose: str = Field(min_length=5, max_length=500)
    duration_minutes: int = Field(default=30, ge=10, le=180)

@router.post("/companion")
async def companion(payload: CompanionInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(Profile).where(Profile.user_id == user.id))
    if not profile: raise HTTPException(400, "Complete your profile first.")
    person = unpack(profile)
    prompt = ("You are Crosslore Companion, a practical professional thinking partner. Use the member context "
      "without inventing facts. Help with decisions, learning, networking and collaboration. Give a concise "
      "answer and end with 1-3 actionable next steps. If the request needs expertise beyond the supplied context, "
      "say what should be validated. Return JSON {answer:string, next_steps:string[], suggested_people:string[]}. "
      "Member context: "+json.dumps(person, ensure_ascii=False)+". Request: "+payload.message)
    result = await gemini_json(prompt)
    if isinstance(result, dict) and "answer" in result:
        return {**result, "mode":"gemini-ai"}
    return {"mode":"guided-fallback","answer":"I can help you turn this into a concrete professional next step. Start by defining the outcome, the people affected and what evidence would change your mind. Your profile context: "+(profile.headline or profile.role or "professional learner")+" in "+(profile.industry or "your field")+".","next_steps":["Write the outcome you want in one sentence.","Identify one assumption that needs validation.","Find one person with a complementary perspective and ask a focused question."],"suggested_people":["A practitioner who has solved a similar problem","Someone from a different industry who can challenge your assumptions"]}

@router.post("/growth")
async def growth_navigator(payload: GrowthInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(Profile).where(Profile.user_id == user.id))
    if not profile: raise HTTPException(400, "Complete your profile first.")
    prompt = ("Create a realistic professional growth plan for this Crosslore member. Never invent credentials or "
      "guarantee outcomes. Return JSON {north_star:string, milestones:[{period:string, focus:string, actions:string[]}], "
      "skills_to_build:string[], people_to_meet:[{expertise:string, reason:string}], progress_signal:string}. "
      "Goal: "+payload.goal+". Horizon: "+payload.horizon+". Profile: "+json.dumps(unpack(profile), ensure_ascii=False))
    result = await gemini_json(prompt)
    if isinstance(result, dict) and "milestones" in result: return {**result,"mode":"gemini-ai"}
    return {"mode":"guided-fallback","north_star":"Make measurable progress toward: "+payload.goal,"milestones":[{"period":"Weeks 1–2","focus":"Clarify the gap","actions":["Define a measurable outcome","Review your current skills and evidence"]},{"period":"Weeks 3–6","focus":"Learn by doing","actions":["Complete one small practical project","Ask an experienced practitioner for feedback"]},{"period":"Weeks 7–"+("12" if "90" in payload.horizon else "end"),"focus":"Demonstrate progress","actions":["Publish a concise project reflection","Review progress and choose the next challenge"]}],"skills_to_build":json.loads(profile.skills or "[]")[:3] or ["Problem framing","Communication","Domain fundamentals"],"people_to_meet":[{"expertise":"A practitioner in "+(profile.industry or "your target field"),"reason":"To validate the skills and standards that matter in practice."},{"expertise":"A professional from an adjacent field","reason":"To broaden your perspective and discover complementary approaches."}],"progress_signal":"A completed project or documented outcome that another person can review."}

@router.post("/ask-expert")
async def ask_expert(payload: AskExpertInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    blocked=[]
    from app.models import Block
    blocked += db.scalars(select(Block.blocked_id).where(Block.blocker_id==user.id)).all()
    blocked += db.scalars(select(Block.blocker_id).where(Block.blocked_id==user.id)).all()
    people=[unpack(p) for p in db.scalars(select(Profile).where(Profile.user_id!=user.id)).all() if p.user_id not in set(blocked)]
    if not people: return {"mode":"profile-match","question":payload.question,"matches":[]}
    prompt=("Match this question to professionals who may be able to offer insight. Do not imply they have agreed "
      "to answer. Return JSON {matches:[{profile_id:int, why:string, suggested_question:string}]} with at most 5. "
      "Question: "+payload.question+". Preferred field: "+payload.field+". Profiles: "+json.dumps(people,ensure_ascii=False))
    result=await gemini_json(prompt)
    by_id={p["id"]:p for p in people}
    if isinstance(result,dict) and isinstance(result.get("matches"),list):
        matches=[{**by_id[x["profile_id"]], "why":str(x.get("why","Relevant expertise")), "suggested_question":str(x.get("suggested_question",payload.question))} for x in result["matches"] if x.get("profile_id") in by_id]
        return {"mode":"gemini-ai","question":payload.question,"matches":matches[:5]}
    terms=set(payload.question.lower().split())
    ranked=[]
    for p in people:
        hay=" ".join([p["industry"],p["role"],p["headline"],p["about"],*p["skills"],*p["interests"]]).lower()
        score=sum(1 for t in terms if len(t)>3 and t in hay)
        if score: ranked.append((score,p))
    ranked.sort(key=lambda x:x[0],reverse=True)
    return {"mode":"keyword-fallback","question":payload.question,"matches":[{**p,"why":"Profile contains related expertise or interests. Ask permission before expecting a response.","suggested_question":payload.question} for _,p in ranked[:5]]}

@router.post("/skill-exchange")
def skill_exchange(payload: SkillExchangeInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.models import Block
    blocked=set(db.scalars(select(Block.blocked_id).where(Block.blocker_id==user.id)).all()+db.scalars(select(Block.blocker_id).where(Block.blocked_id==user.id)).all())
    profiles=db.scalars(select(Profile).where(Profile.user_id!=user.id)).all()
    matches=[]
    for p in profiles:
        if p.user_id in blocked: continue
        data=unpack(p)
        text_blob=" ".join(data["skills"]+data["interests"]+[data["headline"],data["about"]]).lower()
        wanted=payload.seeking.lower()
        offered=payload.offer.lower()
        score=(3 if wanted in text_blob else 0)+(1 if any(w in text_blob for w in wanted.split() if len(w)>3) else 0)
        if score: matches.append({**data,"match_reason":"May be able to help with: "+payload.seeking,"exchange_idea":"You could offer "+payload.offer+" in return for learning about "+payload.seeking+"."})
    return {"mode":"profile-match","matches":matches[:10],"note":"Contact members to ask whether they are open to a reciprocal skill exchange."}

@router.post("/meeting-kit")
async def meeting_kit(payload: MeetingInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile=db.scalar(select(Profile).where(Profile.user_id==user.id))
    prompt=("Create a practical meeting kit. Return JSON {title:string, agenda:[{minutes:int, topic:string, prompts:string[]}], "
      "desired_outcome:string, follow_up_template:string}. Purpose: "+payload.purpose+". Duration minutes: "+str(payload.duration_minutes)+
      ". Member profile: "+json.dumps(unpack(profile),ensure_ascii=False) if profile else "Create a practical meeting kit for "+payload.purpose)
    result=await gemini_json(prompt)
    if isinstance(result,dict) and "agenda" in result: return {**result,"mode":"gemini-ai"}
    first=max(5,payload.duration_minutes//4); middle=max(5,payload.duration_minutes//2); last=max(5,payload.duration_minutes-first-middle)
    return {"mode":"guided-fallback","title":"Conversation: "+payload.purpose[:70],"agenda":[{"minutes":first,"topic":"Context and introductions","prompts":["What brings each person to this conversation?","What would make this time valuable?"]},{"minutes":middle,"topic":"Explore the opportunity","prompts":["What do we know and what remains uncertain?","Where could our perspectives complement each other?"]},{"minutes":last,"topic":"Agree on a next step","prompts":["What is one useful action?","Who will follow up, and by when?"]}],"desired_outcome":"A shared understanding and one voluntary next step.","follow_up_template":"Thanks for the conversation. My key takeaways were: [takeaways]. The next step we discussed was: [action]. Let me know if I missed anything."}

@router.get("/communities")
def communities():
    names=["Technology & AI","Entrepreneurship","Healthcare & Life Sciences","Design & Creative Practice","Finance & Economics","Education & Research","Climate & Sustainability","Public Policy & Society"]
    return [{"name":n,"description":"A cross-disciplinary space to exchange practical perspectives and questions.","topics":["introductions","questions","projects"]} for n in names]

@router.get("/showcase")
def showcase(db: Session=Depends(get_db)):
    projects=db.scalars(select(Project).order_by(Project.created_at.desc()).limit(50)).all()
    return [{"id":p.id,"title":p.title,"description":p.description,"skills_needed":json.loads(p.skills_needed or "[]"),"status":p.status} for p in projects]

@router.get("/reputation")
def reputation(user: User=Depends(get_current_user), db: Session=Depends(get_db)):
    posts=db.scalar(select(func.count(Post.id)).where(Post.author_id==user.id)) or 0
    projects=db.scalar(select(func.count(Project.id)).where(Project.owner_id==user.id)) or 0
    mentorship=db.scalar(select(func.count(MentorshipRequest.id)).where(MentorshipRequest.requester_id==user.id, MentorshipRequest.status=="accepted")) or 0
    events=db.scalar(select(func.count(Event.id)).where(Event.host_id==user.id)) or 0
    return {"contributions":{"posts":posts,"projects":projects,"mentorships_started":mentorship,"events_hosted":events},"note":"Contribution signals are descriptive, not a popularity score."}


class WorkspaceProjectInput(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(default="", max_length=2000)
    skills_needed: list[str] = Field(default_factory=list, max_length=20)

class WorkspaceTaskInput(BaseModel):
    project_id: int
    title: str = Field(min_length=2, max_length=180)
    description: str = Field(default="", max_length=1000)
    due_date: str = Field(default="", max_length=40)

class WorkspaceTaskUpdate(BaseModel):
    status: str = Field(pattern="^(todo|in_progress|done)$")

@router.post("/workspace/projects")
def create_workspace_project(payload: WorkspaceProjectInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project=Project(owner_id=user.id,title=payload.title,description=payload.description,skills_needed=json.dumps(payload.skills_needed))
    db.add(project); db.commit(); db.refresh(project)
    return {"id":project.id,"title":project.title,"description":project.description,"skills_needed":payload.skills_needed,"status":project.status}

@router.get("/workspace/projects")
def list_workspace_projects(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    projects=db.scalars(select(Project).where(Project.owner_id==user.id).order_by(Project.created_at.desc())).all()
    return [{"id":p.id,"title":p.title,"description":p.description,"skills_needed":json.loads(p.skills_needed or "[]"),"status":p.status} for p in projects]

@router.post("/workspace/tasks")
def create_workspace_task(payload: WorkspaceTaskInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project=db.scalar(select(Project).where(Project.id==payload.project_id,Project.owner_id==user.id))
    if not project: raise HTTPException(404,"Workspace project not found.")
    task=WorkspaceTask(project_id=project.id,owner_id=user.id,title=payload.title,description=payload.description,due_date=payload.due_date)
    db.add(task); db.commit(); db.refresh(task)
    return {"id":task.id,"project_id":task.project_id,"title":task.title,"description":task.description,"status":task.status,"due_date":task.due_date}

@router.get("/workspace/tasks")
def list_workspace_tasks(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tasks=db.scalars(select(WorkspaceTask).where(WorkspaceTask.owner_id==user.id).order_by(WorkspaceTask.created_at.desc())).all()
    return [{"id":t.id,"project_id":t.project_id,"title":t.title,"description":t.description,"status":t.status,"due_date":t.due_date} for t in tasks]

@router.patch("/workspace/tasks/{task_id}")
def update_workspace_task(task_id: int, payload: WorkspaceTaskUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    task=db.scalar(select(WorkspaceTask).where(WorkspaceTask.id==task_id,WorkspaceTask.owner_id==user.id))
    if not task: raise HTTPException(404,"Task not found.")
    task.status=payload.status; db.commit(); db.refresh(task)
    return {"id":task.id,"status":task.status}
