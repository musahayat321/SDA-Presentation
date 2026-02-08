from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any
import uuid

from core_components import MemoryManager, MessageBus, Message, MessageType
from specialized_agents import SearchAgent, SummarizationAgent, GapIdentificationAgent, CoordinatorAgent

app = FastAPI(title="Multi-Agent Research System API")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global system state
memory = MemoryManager()
message_bus = MessageBus()

# Initialize agents
search_agent = SearchAgent("search_agent", memory, message_bus)
summary_agent = SummarizationAgent("summary_agent", memory, message_bus)
gap_agent = GapIdentificationAgent("gap_agent", memory, message_bus)
coordinator = CoordinatorAgent("coordinator", memory, message_bus)

class ResearchRequest(BaseModel):
    query: str
    scope: str = "broad"

class ResearchStatus(BaseModel):
    job_id: str
    status: str
    progress: int
    current_step: str

active_jobs = {}

def run_research_workflow(job_id: str, query: str, scope: str):
    active_jobs[job_id]["status"] = "running"
    
    # 1. Search
    active_jobs[job_id]["current_step"] = "Searching papers..."
    active_jobs[job_id]["progress"] = 10
    search_task = {"action": "search_papers", "parameters": {"query": query, "max_results": 20}}
    search_result = search_agent.execute_task("task_1", search_task)
    
    if search_result["status"] == "success":
        paper_ids = search_result["result"]["paper_ids"]
        active_jobs[job_id]["progress"] = 40
        
        # 2. Summarize
        active_jobs[job_id]["current_step"] = "Summarizing papers..."
        summary_task = {"action": "summarize_batch", "parameters": {"paper_ids": paper_ids}}
        summary_result = summary_agent.execute_task("task_2", summary_task)
        
        if summary_result["status"] == "success":
            active_jobs[job_id]["progress"] = 70
            
            # 3. Gap Analysis
            active_jobs[job_id]["current_step"] = "Identifying research gaps..."
            gap_task = {"action": "identify_gaps"}
            gap_result = gap_agent.execute_task("task_3", gap_task)
            
            if gap_result["status"] == "success":
                active_jobs[job_id]["progress"] = 100
                active_jobs[job_id]["status"] = "completed"
                active_jobs[job_id]["current_step"] = "Synthesis complete"
                return
                
    active_jobs[job_id]["status"] = "error"
    active_jobs[job_id]["current_step"] = "Workflow failed"

@app.post("/research", response_model=Dict[str, str])
async def start_research(request: ResearchRequest, background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())
    active_jobs[job_id] = {
        "status": "pending",
        "progress": 0,
        "current_step": "Initializing...",
        "query": request.query
    }
    background_tasks.add_task(run_research_workflow, job_id, request.query, request.scope)
    return {"job_id": job_id}

@app.get("/status/{job_id}", response_model=ResearchStatus)
async def get_status(job_id: str):
    if job_id not in active_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    job = active_jobs[job_id]
    return {
        "job_id": job_id,
        "status": job["status"],
        "progress": job["progress"],
        "current_step": job["current_step"]
    }

@app.get("/results/{job_id}")
async def get_results(job_id: str):
    if job_id not in active_jobs or active_jobs[job_id]["status"] != "completed":
        raise HTTPException(status_code=404, detail="Results not ready")
    
    report = coordinator.synthesize_report()
    return report

@app.get("/papers")
async def get_all_papers():
    papers = [p.to_dict() for p in memory.knowledge_base["papers"].values()]
    return papers

@app.post("/checkpoint")
async def create_checkpoint():
    cid = memory.create_checkpoint()
    return {"checkpoint_id": cid}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
