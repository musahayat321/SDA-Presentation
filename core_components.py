import uuid
import datetime
import json
import copy
from abc import ABC, abstractmethod
from enum import Enum
from typing import Dict, List, Any, Optional

class MessageType(Enum):
    TASK_ASSIGNMENT = "task_assignment"
    TASK_RESULT = "task_result"
    STATUS_UPDATE = "status_update"
    ERROR = "error"
    QUERY = "query"

class Priority(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

class Paper:
    def __init__(self, id: str, title: str, authors: List[str], year: int, abstract: str, venue: str = "", citations: int = 0, url: str = ""):
        self.id = id
        self.title = title
        self.authors = authors
        self.year = year
        self.abstract = abstract
        self.venue = venue
        self.citations = citations
        self.url = url
        self.summary = {}  # multi-level summaries
        self.methodology = ""
        self.full_content = "" # Detailed paper content
        self.metadata = {}

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "authors": self.authors,
            "year": self.year,
            "abstract": self.abstract,
            "venue": self.venue,
            "citations": self.citations,
            "url": self.url,
            "summary": self.summary,
            "methodology": self.methodology,
            "full_content": self.full_content,
            "metadata": self.metadata
        }

class Message:
    def __init__(self, from_agent: str, to_agent: str, msg_type: MessageType, payload: Dict, priority: Priority = Priority.MEDIUM):
        self.id = str(uuid.uuid4())
        self.timestamp = datetime.datetime.now().isoformat()
        self.from_agent = from_agent
        self.to_agent = to_agent
        self.msg_type = msg_type
        self.payload = payload
        self.priority = priority

    def to_dict(self):
        return {
            "id": self.id,
            "timestamp": self.timestamp,
            "from_agent": self.from_agent,
            "to_agent": self.to_agent,
            "msg_type": self.msg_type.value,
            "payload": self.payload,
            "priority": self.priority.value
        }

class MemoryManager:
    """Three-tier memory system"""
    def __init__(self):
        self.working_memory = {}      # Short-term (tasks, active states)
        self.knowledge_base = {       # Long-term (papers, findings)
            "papers": {},
            "findings": [],
            "research_context": {}
        }
        self.episodic_memory = []     # Session (interaction history)
        self.checkpoints = {}

    def set_working_data(self, key: str, value: Any):
        self.working_memory[key] = value

    def get_working_data(self, key: str) -> Any:
        return self.working_memory.get(key)

    def store_paper(self, paper: Paper):
        self.knowledge_base["papers"][paper.id] = paper

    def get_paper(self, paper_id: str) -> Optional[Paper]:
        return self.knowledge_base["papers"].get(paper_id)

    def log_finding(self, finding: Dict):
        self.knowledge_base["findings"].append(finding)

    def log_interaction(self, interaction: Dict):
        self.episodic_memory.append(interaction)

    def create_checkpoint(self) -> str:
        checkpoint_id = str(uuid.uuid4())
        self.checkpoints[checkpoint_id] = {
            "timestamp": datetime.datetime.now().isoformat(),
            "working_memory": copy.deepcopy(self.working_memory),
            "knowledge_base": copy.deepcopy(self.knowledge_base),
            "episodic_memory": copy.deepcopy(self.episodic_memory)
        }
        return checkpoint_id

    def restore_checkpoint(self, checkpoint_id: str) -> bool:
        if checkpoint_id in self.checkpoints:
            cp = self.checkpoints[checkpoint_id]
            self.working_memory = copy.deepcopy(cp["working_memory"])
            self.knowledge_base = copy.deepcopy(cp["knowledge_base"])
            self.episodic_memory = copy.deepcopy(cp["episodic_memory"])
            return True
        return False

class MessageBus:
    def __init__(self):
        self.subscribers = {} # agent_id -> list of messages
        self.history = []

    def subscribe(self, agent_id: str):
        if agent_id not in self.subscribers:
            self.subscribers[agent_id] = []

    def publish(self, message: Message):
        self.history.append(message)
        if message.to_agent == "broadcast":
            for agent_id in self.subscribers:
                self.subscribers[agent_id].append(message)
        elif message.to_agent in self.subscribers:
            self.subscribers[message.to_agent].append(message)

    def get_messages(self, agent_id: str) -> List[Message]:
        if agent_id in self.subscribers:
            msgs = self.subscribers[agent_id]
            self.subscribers[agent_id] = []
            return sorted(msgs, key=lambda x: (x.priority.value == "high", x.timestamp), reverse=True)
        return []

class BaseAgent(ABC):
    """Abstract base for all agents"""
    def __init__(self, agent_id: str, memory: MemoryManager, message_bus: MessageBus):
        self.agent_id = agent_id
        self.memory = memory
        self.message_bus = message_bus
        self.message_bus.subscribe(agent_id)
        self.state = {"status": "idle", "current_task": None}
        self.capabilities = []

    @abstractmethod
    def process_task(self, task: Dict) -> Dict:
        pass

    def execute_task(self, task_id: str, task_data: Dict) -> Dict:
        self.state["status"] = "busy"
        self.state["current_task"] = task_id
        try:
            result = self.process_task(task_data)
            self.state["status"] = "idle"
            self.state["current_task"] = None
            return {"status": "success", "result": result}
        except Exception as e:
            self.state["status"] = "error"
            return {"status": "error", "message": str(e)}
