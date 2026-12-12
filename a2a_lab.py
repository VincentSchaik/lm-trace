"""A2A for LM Trace: a remote agent that the Multi-agent page can call (A2A protocol 1.0, JSON-RPC binding).

The agent runs on its own port (8766), so it has a different origin from the pages (8765): for the page it is a
remote agent. The page knows only its agent card and talks to it only over HTTP.

- GET  /.well-known/agent-card.json   the agent card: who the agent is, its skills, where and how to call it. Public.
- POST /a2a                           JSON-RPC 2.0: SendMessage, GetTask, CancelTask.

Each SendMessage makes a task. The agent works on it in a thread, and the task goes from TASK_STATE_SUBMITTED to
TASK_STATE_WORKING to a final state. With returnImmediately, SendMessage returns at once and the client polls GetTask;
without it, SendMessage waits until the task is done (the spec default). Tasks are kept in memory only.

Authentication: an HTTP Bearer token (the card says so in securitySchemes). The owner makes the token on the Settings
page; the page shows it once. This module keeps only its SHA-256 hash, in the file a2a-token.json (not in Git). With no
token made, the agent accepts no calls. A call without the right token gets HTTP 401.

Step 1: the agent only echoes the message (no model yet).
"""
import datetime, hashlib, hmac, http.server, json, os, secrets, threading, time, uuid

PORT = int(os.environ.get("A2A_PORT", "8766"))
VERSION = "1.0"  # the A2A protocol version that this server supports
LOCAL = ("localhost", "127.0.0.1", "[::1]")
HOSTS = {h for n in LOCAL for h in (n, f"{n}:{PORT}")}
URL = f"http://localhost:{PORT}"
MAX_BODY = 1_000_000
MAX_TASKS = 200  # the oldest task is dropped first
WAIT = 120  # seconds: the longest SendMessage waits for a task without returnImmediately
FINAL = {"TASK_STATE_COMPLETED", "TASK_STATE_FAILED", "TASK_STATE_CANCELED", "TASK_STATE_REJECTED"}
ECHO_DELAY = 1.5  # seconds of "work", so polling shows TASK_STATE_WORKING

TOKEN_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "a2a-token.json")
status = {"running": False, "url": URL, "error": None}  # for the Settings page
tasks = {}  # id -> task (the A2A Task object)
lock = threading.Lock()
origins = set()  # the origins of the LM Trace pages, set by start()


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def card():
    return {
        "name": "Market agent",
        "description": "Answers questions about markets. (Step 1: it only echoes the question.)",
        "supportedInterfaces": [{"url": URL + "/a2a", "protocolBinding": "JSONRPC", "protocolVersion": VERSION}],
        "provider": {"organization": "LM Trace", "url": "http://localhost:8765"},
        "version": "0.1.0",
        "capabilities": {"streaming": False, "pushNotifications": False, "extendedAgentCard": False},
        "defaultInputModes": ["text/plain"],
        "defaultOutputModes": ["text/plain"],
        # One HTTP Bearer scheme, required for every call. The card says how to authenticate, never the token.
        "securitySchemes": {"bearer": {"httpAuthSecurityScheme": {
            "scheme": "Bearer", "description": "A token from the owner of this agent (LM Trace: Settings > A2A server)."}}},
        "securityRequirements": [{"schemes": {"bearer": {"list": []}}}],
        "skills": [{"id": "echo", "name": "Echo", "description": "Sends the question back, to test the A2A connection.",
                    "tags": ["test"], "examples": ["Hello, Market agent"]}],
    }


# ---- The token: only its hash is kept, so nobody can read it back (the page shows it once, when it is made).

def _hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def _saved():
    try:
        with open(TOKEN_FILE) as f:
            d = json.load(f)
        return d if isinstance(d, dict) and isinstance(d.get("sha256"), str) else None
    except (OSError, ValueError):
        return None


def token_state():
    """For the Settings page: whether a token is set, when it was made, and its last 4 characters. Never the token."""
    d = _saved()
    return {"set": bool(d), "created": d and d.get("created"), "hint": d and d.get("hint")}


def generate_token():
    """Make a new token (the old one stops at once). Returns the token: the only time anybody sees it."""
    token = "a2a_" + secrets.token_urlsafe(32)
    fd = os.open(TOKEN_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump({"sha256": _hash(token), "created": now(), "hint": token[-4:]}, f)
    return token


def revoke_token():
    try:
        os.remove(TOKEN_FILE)
    except FileNotFoundError:
        pass


def check_auth(header):
    """None if the Authorization header has the right Bearer token, else the reason for the 401."""
    d = _saved()
    if not d:
        return "This agent has no token yet. Its owner makes one in LM Trace: Settings > A2A server."
    scheme, _, token = (header or "").partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return "Send the header Authorization: Bearer <token>."
    if not hmac.compare_digest(_hash(token.strip()), d["sha256"]):
        return "The token is wrong, or it was revoked."
    return None


class RpcError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code, self.message = code, message


def view(task, history_length=None):
    """A copy of the task for the client. historyLength 0 leaves out the history; n keeps the last n messages."""
    with lock:
        t = json.loads(json.dumps(task))
    if history_length is not None:
        if history_length == 0:
            t.pop("history", None)
        else:
            t["history"] = t.get("history", [])[-history_length:]
    return t


def set_state(task, state, text=None):
    with lock:
        if task["status"]["state"] in FINAL:
            return False  # canceled meanwhile: do not overwrite
        task["status"] = {"state": state, "timestamp": now()}
        if text is not None:
            task["status"]["message"] = {"messageId": str(uuid.uuid4()), "role": "ROLE_AGENT", "parts": [{"text": text}],
                                         "taskId": task["id"], "contextId": task["contextId"]}
        return True


def work(task, text):
    """The agent itself. Step 1: echo."""
    time.sleep(0.2)
    if not set_state(task, "TASK_STATE_WORKING"):
        return
    time.sleep(ECHO_DELAY)
    answer = f"Echo: {text}"
    with lock:
        if task["status"]["state"] in FINAL:
            return
        task["artifacts"] = [{"artifactId": str(uuid.uuid4()), "name": "answer", "parts": [{"text": answer}]}]
    set_state(task, "TASK_STATE_COMPLETED")


def send_message(params):
    msg = params.get("message")
    if not isinstance(msg, dict) or not isinstance(msg.get("messageId"), str) or not msg["messageId"]:
        raise RpcError(-32602, "params.message with a messageId is required")
    if msg.get("role") != "ROLE_USER":
        raise RpcError(-32602, "message.role must be ROLE_USER")
    parts = msg.get("parts")
    if not isinstance(parts, list) or not parts:
        raise RpcError(-32602, "message.parts must be a list with at least one part")
    texts = [p["text"] for p in parts if isinstance(p, dict) and isinstance(p.get("text"), str)]
    if len(texts) != len(parts):
        raise RpcError(-32005, "this agent accepts text parts only")  # ContentTypeNotSupportedError
    if msg.get("taskId"):
        raise RpcError(-32004, "this agent does not continue tasks: send a new message without taskId")  # UnsupportedOperation
    conf = params.get("configuration") or {}
    if not isinstance(conf, dict):
        raise RpcError(-32602, "params.configuration must be an object")
    hl = conf.get("historyLength")
    if hl is not None and (type(hl) is not int or hl < 0):
        raise RpcError(-32602, "configuration.historyLength must be an integer, 0 or more")
    text = "\n".join(texts)
    task_id, context_id = str(uuid.uuid4()), msg.get("contextId") or str(uuid.uuid4())
    user = {**msg, "taskId": task_id, "contextId": context_id}
    task = {"id": task_id, "contextId": context_id, "status": {"state": "TASK_STATE_SUBMITTED", "timestamp": now()},
            "history": [user]}
    with lock:
        tasks[task_id] = task
        while len(tasks) > MAX_TASKS:
            tasks.pop(next(iter(tasks)))
    threading.Thread(target=work, args=(task, text), daemon=True).start()
    if not conf.get("returnImmediately"):
        end = time.time() + WAIT
        while time.time() < end and task["status"]["state"] not in FINAL:
            time.sleep(0.1)
    return {"task": view(task, hl)}


def find(params):
    tid = params.get("id")
    if not isinstance(tid, str):
        raise RpcError(-32602, "params.id is required")
    with lock:
        task = tasks.get(tid)
    if not task:
        raise RpcError(-32001, "task not found")  # TaskNotFoundError: also after a restart, tasks live in memory
    return task


def get_task(params):
    hl = params.get("historyLength")
    if hl is not None and (type(hl) is not int or hl < 0):
        raise RpcError(-32602, "historyLength must be an integer, 0 or more")
    return view(find(params), hl)


def cancel_task(params):
    task = find(params)
    if not set_state(task, "TASK_STATE_CANCELED"):
        raise RpcError(-32002, "the task is already in a final state")  # TaskNotCancelableError
    return view(task)


METHODS = {"SendMessage": send_message, "GetTask": get_task, "CancelTask": cancel_task}


def rpc(body, version):
    """One JSON-RPC request -> one JSON-RPC response (a dict)."""
    try:
        req = json.loads(body)
    except ValueError:
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
    rid = req.get("id") if isinstance(req, dict) else None
    try:
        if not isinstance(req, dict) or req.get("jsonrpc") != "2.0" or not isinstance(req.get("method"), str):
            raise RpcError(-32600, "invalid request")
        if version != VERSION:  # an empty header means 0.3 (the spec)
            raise RpcError(-32009, f"A2A-Version {version or '0.3 (no header)'} is not supported: send A2A-Version: {VERSION}")
        fn = METHODS.get(req["method"])
        if not fn:
            raise RpcError(-32601, f"method not found: {req['method']}")
        params = req.get("params") or {}
        if not isinstance(params, dict):
            raise RpcError(-32602, "params must be an object")
        return {"jsonrpc": "2.0", "id": rid, "result": fn(params)}
    except RpcError as e:
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": e.code, "message": e.message}}


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, obj=None, headers=()):
        body = b"" if obj is None else json.dumps(obj).encode()
        self.send_response(code)
        for k, v in headers:
            self.send_header(k, v)
        origin = self.headers.get("Origin")
        if origin in origins:  # CORS: only the LM Trace pages may call this agent from a browser
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        if obj is not None:
            self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _blocked(self):
        """403 unless the Host is local (blocks DNS rebinding) and a browser Origin, if any, is an LM Trace page."""
        origin = self.headers.get("Origin")
        ok = self.headers.get("Host", "").lower() in HOSTS and (origin is None or origin in origins)
        if not ok:
            self._send(403, {"error": "forbidden: this agent accepts requests from localhost and LM Trace only"})
        return not ok

    def do_OPTIONS(self):  # the CORS preflight of the browser
        if self._blocked():
            return
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", self.headers.get("Origin", ""))
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, A2A-Version")
        self.send_header("Access-Control-Max-Age", "600")
        self.send_header("Vary", "Origin")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        if self._blocked():
            return
        if self.path == "/.well-known/agent-card.json":
            return self._send(200, card())
        self._send(404, {"error": "not found"})

    def do_POST(self):
        if self._blocked():
            return
        if self.path != "/a2a":
            return self._send(404, {"error": "not found"})
        if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
            return self._send(415, {"error": "Content-Type must be application/json"})
        n = int(self.headers.get("Content-Length") or 0)
        if not 0 < n <= MAX_BODY:
            return self._send(413, {"error": "body too large or empty"})
        body = self.rfile.read(n)
        reason = check_auth(self.headers.get("Authorization"))  # before anything else
        if reason:
            return self._send(401, {"error": {"message": reason}}, [("WWW-Authenticate", 'Bearer realm="a2a"')])
        self._send(200, rpc(body, (self.headers.get("A2A-Version") or "").strip()))


def start(page_origins):
    """Start the agent in a thread. If the port is busy, LM Trace still runs: status says why."""
    origins.update(page_origins)
    try:
        server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError as e:
        status.update(running=False, error=f"port {PORT}: {e.strerror or e}")
        print(f"A2A: did not start ({status['error']})")
        return None
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    status.update(running=True, error=None)
    print(f"A2A: Market agent on {URL}  (card: {URL}/.well-known/agent-card.json)")
    return server
