"""Single-worker queue with observable states, safe cancellation before execution."""
from dataclasses import dataclass
from queue import Queue, Empty
from threading import Thread, Event, Lock
from uuid import uuid4

@dataclass
class Job:
    id:str
    title:str
    action:object
    state:str="queued"
    detail:str=""

class JobQueue:
    def __init__(self, on_idle=None):
        self.on_idle=on_idle
        self._jobs=Queue();self.events=Queue();self.jobs={};self._lock=Lock()
        self._closing=False;self._thread=Thread(target=self._run,daemon=True);self._thread.start()
    def submit(self,title,action):
        with self._lock:
            if self._closing:raise RuntimeError("Queue is closing.")
            job=Job(uuid4().hex,title,action);self.jobs[job.id]=job;self._jobs.put(job)
        self.events.put((job.id,job.state,job.detail));return job.id
    def preview(self, action):
        # Serialize PDFium with conversions without adding previews to job history.
        job = Job(uuid4().hex, "미리보기", action)
        with self._lock:
            if self._closing:
                raise RuntimeError("Queue is closing.")
            self._jobs.put(job)
        return job

    def cancel_preview(self, job):
        with self._lock:
            if job.state == "queued":
                job.action = None
                job.state = "cancelled"

    def cancel(self,key):
        with self._lock:
            job=self.jobs.get(key)
            if job and job.state=="queued":
                job.action=None;job.state="cancelled";self.events.put((key,job.state,""));return True
        return False
    def _run(self):
        while True:
            try:
                job=self._jobs.get(timeout=90 if self.on_idle else None)
            except Empty:
                self.on_idle()
                continue
            if job is None:self._jobs.task_done();break
            with self._lock:
                if job.state=="cancelled":self._jobs.task_done();continue
                job.state="running"
            if job.id in self.jobs:self.events.put((job.id,"running",""))
            try:
                job.action()
                state,detail="complete",""
            except Exception as e:
                state,detail="failed",str(e)
            with self._lock:
                job.action=None
                job.state,job.detail=state,detail
            if job.id in self.jobs:self.events.put((job.id,state,detail))
            self._jobs.task_done()
    def close(self):
        with self._lock:
            self._closing=True
            for job in self.jobs.values():
                if job.state=="queued":job.state="cancelled"
            self._jobs.put(None)
