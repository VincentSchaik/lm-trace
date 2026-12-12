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

The agent itself (the client never sees this part): the Finance agent, an LLM loop on LM Studio with two tools,
crypto_price (Coinbase) and exchange_rate (Frankfurter). Every network hop has a limit: a timeout on each model call
and each tool call, bounded retries with backoff, at most MAX_STEPS model calls, and a time budget for the whole task.
When a limit is hit, the task ends as TASK_STATE_FAILED with the reason.
"""
import datetime, decimal, hashlib, hmac, http.server, json, os, re, secrets, threading, time, urllib.error, urllib.parse, urllib.request, uuid

PORT = int(os.environ.get("A2A_PORT", "8766"))
VERSION = "1.0"  # the A2A protocol version that this server supports
LOCAL = ("localhost", "127.0.0.1", "[::1]")
HOSTS = {h for n in LOCAL for h in (n, f"{n}:{PORT}")}
URL = f"http://localhost:{PORT}"
MAX_BODY = 1_000_000
MAX_TASKS = 200  # the oldest task is dropped first
WAIT = 120  # seconds: the longest SendMessage waits for a task without returnImmediately
FINAL = {"TASK_STATE_COMPLETED", "TASK_STATE_FAILED", "TASK_STATE_CANCELED", "TASK_STATE_REJECTED"}
MODEL = os.environ.get("A2A_MODEL", "qwen/qwen3-4b")  # the model of the Finance agent (Settings page: a2a-agent.json)
MAX_STEPS = 6  # model calls per task
MAX_TOKENS = 4096  # per model call: thinking models need room
MODEL_TIMEOUT = 120  # seconds, per model call
TOOL_TIMEOUT = 10  # seconds, per tool request
BUDGET = 240  # seconds for the whole task
lms = {"url": "http://localhost:1234", "headers": lambda: {"Content-Type": "application/json"}}  # set by start()

TOKEN_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "a2a-token.json")
SETTINGS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "a2a-agent.json")  # the owner's settings: the model
status = {"running": False, "url": URL, "error": None}  # for the Settings page
tasks = {}  # id -> task (the A2A Task object)
runs = {}  # id -> the inside of the run: model, tool calls and results. Never sent to the client (the owner view only).
lock = threading.Lock()
origins = set()  # the origins of the LM Trace pages, set by start()


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def card():
    return {
        "name": "Finance agent",
        "description": "Answers questions about crypto prices and currency conversion, with live data. "
                       "Send one question in plain words, with the amounts, for example: What is 0.5 BTC in CAD?",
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
        "skills": [
            {"id": "crypto-prices", "name": "Crypto prices", "tags": ["crypto", "prices"],
             "description": "The current spot price of a coin, or the value of an amount of a coin, in a currency.",
             "examples": ["What is the price of Ether in USD?", "What is 0.5 BTC in CAD?"]},
            {"id": "currency-conversion", "name": "Currency conversion", "tags": ["currency", "exchange rates"],
             "description": "Converts an amount from one currency to another at today's reference rate.",
             "examples": ["How much is 250 EUR in CAD?"]},
        ],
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


# ---- The agent itself: the Finance agent. Only this server sees its model, system prompt and tools.

SYSTEM = ("You are a finance agent. Use your tools for every price and every conversion: never guess a price or a rate, "
          "and never calculate in your head. For an amount of a coin (0.5 BTC), give it to crypto_price as amount. "
          "For an amount of money to change into a coin (50 CAD in ETH), give it to crypto_price as money. "
          "For an amount of money, give the amount to exchange_rate. Answer in one or two short sentences: "
          "the result with its currency, and the date of the data.")

TOOLS = [
    {"type": "function", "function": {
        "name": "crypto_price",
        "description": "The current spot price of a coin from Coinbase. With amount: the value of that many coins. "
                       "With money: how many coins that amount of money buys.",
        "parameters": {"type": "object", "properties": {
            "coin": {"type": "string", "description": "The ticker symbol of the coin, for example BTC or ETH"},
            "currency": {"type": "string", "description": "The 3-letter code of the currency, for example USD or CAD"},
            "amount": {"type": "number", "description": "How many coins, for example 0.5 for 0.5 BTC. Default 1"},
            "money": {"type": "number", "description": "An amount of the currency to change into the coin, for example 50 for 50 CAD in ETH"}},
            "required": ["coin", "currency"]}}},
    {"type": "function", "function": {
        "name": "exchange_rate",
        "description": "Converts an amount from one currency to another at the latest reference rate (Frankfurter). "
                       "Returns the rate, the converted amount and the date of the rate.",
        "parameters": {"type": "object", "properties": {
            "amount": {"type": "number", "description": "The amount to convert"},
            "base": {"type": "string", "description": "The 3-letter code of the currency to convert from, for example USD"},
            "target": {"type": "string", "description": "The 3-letter code of the currency to convert to, for example CAD"}},
            "required": ["amount", "base", "target"]}}},
]


class ToolError(Exception):
    pass


def get_json(url, timeout=TOOL_TIMEOUT, tries=3):
    """GET a public API with a timeout. On 429, 5xx or a network error: retry with backoff (0.5 s, 1 s), at most 3 tries."""
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "LM-Trace-A2A/0.1", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read(500_000))
        except urllib.error.HTTPError as e:
            if e.code != 429 and e.code < 500:
                raise ToolError(f"HTTP {e.code} from {urllib.parse.urlparse(url).hostname}")
            err = f"HTTP {e.code}"
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
            err = str(getattr(e, "reason", e))
        if i < tries - 1:
            time.sleep(0.5 * 2 ** i)
    raise ToolError(f"{urllib.parse.urlparse(url).hostname} did not answer after {tries} tries ({err})")


def number(v, name):
    try:
        d = decimal.Decimal(str(v))
    except decimal.InvalidOperation:
        raise ToolError(f"{name} must be a number")
    if not d.is_finite() or d <= 0:
        raise ToolError(f"{name} must be more than 0")
    return d


def code(v, name, size):
    v = str(v or "").strip().upper()
    if not re.fullmatch(size, v):
        raise ToolError(f"{name} must be a code like " + ("BTC" if name == "coin" else "USD"))
    return v


def plain(d, places=None):
    """2 decimals for 1 or more, else 8 (100 USD is 0.00209868 BTC, not 0.00)."""
    places = places if places is not None else 2 if abs(d) >= 1 else 8
    return f"{d.quantize(decimal.Decimal(1).scaleb(-places), rounding=decimal.ROUND_HALF_UP):f}"


def crypto_price(coin=None, currency=None, amount=None, money=None, **_):
    coin, cur = code(coin, "coin", r"[A-Z0-9]{2,10}"), code(currency, "currency", r"[A-Z]{3}")
    if amount is not None and money is not None:
        raise ToolError("give amount (coins) or money (currency), not both")
    n = number(amount if amount is not None else 1, "amount")
    m = number(money, "money") if money is not None else None
    try:
        d = get_json(f"https://api.coinbase.com/v2/prices/{coin}-{cur}/spot").get("data") or {}
    except ToolError as e:
        raise ToolError(f"Coinbase has no price for {coin}-{cur}" if "HTTP 404" in str(e) else str(e))
    price = number(d.get("amount"), "price")
    out = {"coin": coin, "currency": cur, "price": plain(price)}
    if m is not None:
        out.update(money=f"{m:f}", coins=plain(m / price, 8))
    else:
        out.update(amount=f"{n:f}", value=plain(price * n))
    return {**out, "time": now(), "source": "Coinbase spot price"}


def exchange_rate(amount=None, base=None, target=None, **_):
    n, b, t = number(amount, "amount"), code(base, "base", r"[A-Z]{3}"), code(target, "target", r"[A-Z]{3}")
    try:
        rows = get_json(f"https://api.frankfurter.dev/v2/rates?base={b}&quotes={t}")
    except ToolError as e:
        raise ToolError(f"Frankfurter has no rate for {b} to {t}" if re.search(r"HTTP 4(04|22)", str(e)) else str(e))
    row = next((r for r in rows if isinstance(r, dict) and r.get("quote") == t), None) if isinstance(rows, list) else None
    if not row:
        raise ToolError(f"no rate for {b} to {t}")
    rate = number(row.get("rate"), "rate")
    return {"amount": f"{n:f}", "base": b, "target": t, "rate": f"{rate:f}", "converted": plain(rate * n),
            "date": row.get("date"), "source": "Frankfurter reference rate"}


RUN_TOOL = {"crypto_price": crypto_price, "exchange_rate": exchange_rate}


def chat(messages, timeout, model):
    body = json.dumps({"model": model, "messages": messages, "tools": TOOLS, "temperature": 0, "max_tokens": MAX_TOKENS}).encode()
    req = urllib.request.Request(lms["url"] + "/v1/chat/completions", data=body, headers=lms["headers"]())
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())["choices"][0]
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read()).get("error")
            msg = msg.get("message") if isinstance(msg, dict) else msg
        except ValueError:
            msg = None
        raise ToolError(f"LM Studio: HTTP {e.code}" + (f": {msg}" if msg else ""))
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise ToolError(f"LM Studio did not answer: {getattr(e, 'reason', e)}")


def finance_agent(task, text):
    """The LLM loop. Returns the answer, or raises ToolError with the reason. Stops when the task is canceled."""
    end = time.time() + BUDGET
    model = MODEL  # fixed for the whole task, also if the owner changes it meanwhile
    log = runs.setdefault(task["id"], {"model": model, "steps": []})["steps"]
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}]
    for step in range(1, MAX_STEPS + 1):
        left = end - time.time()
        if left <= 1:
            raise ToolError(f"the task took more than {BUDGET} s")
        if not set_state(task, "TASK_STATE_WORKING", f"Step {step}: thinking"):
            return None  # canceled
        try:
            choice = chat(messages, min(MODEL_TIMEOUT, left), model)
        except ToolError:
            if time.time() >= end - 0.5:  # the timeout was the end of the budget
                raise ToolError(f"the task took more than {BUDGET} s") from None
            raise
        msg = choice.get("message") or {}
        calls = msg.get("tool_calls") or []
        if not calls:
            answer = re.sub(r"<think>.*?</think>", "", msg.get("content") or "", flags=re.S).strip()
            if choice.get("finish_reason") == "length" and not answer:
                raise ToolError(f"the model stopped at the token limit ({MAX_TOKENS}) before it answered")
            if not answer:
                raise ToolError("the model gave an empty answer")
            return answer
        messages.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": calls})
        for c in calls:
            fn = (c.get("function") or {}).get("name")
            if not set_state(task, "TASK_STATE_WORKING", f"Step {step}: looking up data"):
                return None
            try:
                args = json.loads((c.get("function") or {}).get("arguments") or "{}")
                if fn not in RUN_TOOL or not isinstance(args, dict):
                    raise ToolError(f"no tool named {fn}")
                result = RUN_TOOL[fn](**args)
            except (ToolError, ValueError, TypeError) as e:
                result = {"error": str(e)}  # the model sees the error and can try again
            log.append({"step": step, "tool": fn, "arguments": (c.get("function") or {}).get("arguments"), "result": result})
            messages.append({"role": "tool", "tool_call_id": c.get("id"), "content": json.dumps(result)})
    raise ToolError(f"no answer after {MAX_STEPS} model calls")


def load_settings():
    global MODEL
    try:
        with open(SETTINGS_FILE) as f:
            m = json.load(f).get("model")
        if isinstance(m, str) and m.strip():
            MODEL = m.strip()
    except (OSError, ValueError, AttributeError):
        pass


def set_model(model):
    """Settings page: the model of the Finance agent. The next task uses it."""
    global MODEL
    if not isinstance(model, str) or not 0 < len(model.strip()) <= 200:
        raise ValueError("expected a model key")
    MODEL = model.strip()
    with open(SETTINGS_FILE, "w") as f:
        json.dump({"model": MODEL}, f)


def owner_view():
    """Settings page: the inside of the agent, which the client never sees (plus the token state, never the token)."""
    sources = {"crypto_price": "Coinbase", "exchange_rate": "Frankfurter"}
    return {**status, "card": URL + "/.well-known/agent-card.json", "name": card()["name"], "model": MODEL, "system": SYSTEM,
            "tools": [{"name": t["function"]["name"], "description": t["function"]["description"],
                       "source": sources.get(t["function"]["name"])} for t in TOOLS],
            "limits": {"steps": MAX_STEPS, "maxTokens": MAX_TOKENS, "modelTimeout": MODEL_TIMEOUT, "toolTimeout": TOOL_TIMEOUT,
                       "budget": BUDGET},
            "token": token_state()}


def recent_runs(n=10):
    """The owner view (Settings page): the last n tasks with the inside of each run. The client never gets this."""
    with lock:
        items = list(tasks.values())[-n:]
        return [{"id": t["id"], "question": t["history"][0]["parts"][0].get("text") if t.get("history") else None,
                 "state": t["status"]["state"], "time": t["status"].get("timestamp"),
                 **json.loads(json.dumps(runs.get(t["id"], {})))} for t in reversed(items)]


def echo_agent(task, text):
    """A test agent with no model (the unit tests use it)."""
    set_state(task, "TASK_STATE_WORKING")
    time.sleep(0.05)
    return f"Echo: {text}"


AGENT = finance_agent


def work(task, text):
    """Runs the agent on a task in its thread and sets the final state: COMPLETED with the answer, or FAILED with the reason."""
    try:
        answer = AGENT(task, text)
    except ToolError as e:
        set_state(task, "TASK_STATE_FAILED", f"Failed: {e}")
        return
    except Exception as e:  # a bug: the client still gets a final state
        set_state(task, "TASK_STATE_FAILED", f"Failed: internal error ({type(e).__name__})")
        return
    if answer is None:
        return  # canceled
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
            runs.pop(tasks.pop(next(iter(tasks)))["id"], None)
    first = view(task, hl)  # the task as submitted, before the agent starts
    threading.Thread(target=work, args=(task, text), daemon=True).start()
    if conf.get("returnImmediately"):
        return {"task": first}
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


def start(page_origins, lms_url=None, lms_headers=None):
    """Start the agent in a thread. If the port is busy, LM Trace still runs: status says why."""
    origins.update(page_origins)
    load_settings()
    if lms_url:
        lms.update(url=lms_url, headers=lms_headers or lms["headers"])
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
