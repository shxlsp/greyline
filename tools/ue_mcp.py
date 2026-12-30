#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""直连 UE 官方 Unreal MCP (http://127.0.0.1:8000/mcp) 的轻量客户端，仅用标准库。

用法（编辑器开着且已启用 Unreal MCP 后）：
  python tools/ue_mcp.py list-tools
  python tools/ue_mcp.py toolsets
  python tools/ue_mcp.py call list_toolsets '{}'
自检（无需开引擎）：
  python tools/ue_mcp.py --self-test
"""
from __future__ import annotations

import itertools
import json
import sys
import urllib.error
import urllib.request


class McpError(RuntimeError):
    pass


def parse_sse_json(text: str) -> list[dict]:
    """解析 text/event-stream 中的 data: 行（合并同一事件多行 data）。"""
    out: list[dict] = []
    data_lines: list[str] = []
    for raw in text.replace("\r\n", "\n").split("\n"):
        line = raw.rstrip("\r")
        if line.startswith("data:"):
            data_lines.append(line[5:].lstrip())
        elif line == "":
            if data_lines:
                payload = "\n".join(data_lines)
                try:
                    out.append(json.loads(payload))
                except json.JSONDecodeError:
                    pass
                data_lines = []
    if data_lines:
        try:
            out.append(json.loads("\n".join(data_lines)))
        except json.JSONDecodeError:
            pass
    return out


class UnrealMcpClient:
    def __init__(self, url: str = "http://127.0.0.1:8000/mcp", timeout: float = 60.0, protocol_version: str = "2024-11-05") -> None:
        if not (url.startswith("http://127.0.0.1:") or url.startswith("http://localhost:")):
            raise ValueError("安全限制：UnrealMcpClient 只允许连接 127.0.0.1/localhost 本机地址")
        self.url = url
        self.timeout = timeout
        self.protocol_version = protocol_version
        self.session_id: str | None = None
        self._ids = itertools.count(1)
        self.initialized = False

    def _request(self, payload: dict | None, notification: bool = False) -> dict | None:
        data = json.dumps(payload).encode("utf-8") if payload is not None else b""
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id
        req = urllib.request.Request(self.url, data=data if payload is not None else None, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                sid = resp.headers.get("Mcp-Session-Id") or resp.headers.get("mcp-session-id")
                if sid:
                    self.session_id = sid
                body = resp.read().decode("utf-8", errors="replace")
                ctype = resp.headers.get("Content-Type", "")
        except urllib.error.URLError as e:
            raise McpError(f"无法连接 Unreal MCP ({self.url})，请确认 UE 编辑器已打开并启用 Unreal MCP。原始错误: {e}") from e

        if notification or not body.strip():
            return None
        if "text/event-stream" in ctype.lower() or body.lstrip().startswith(("event:", "data:")):
            msgs = parse_sse_json(body)
        else:
            try:
                msgs = [json.loads(body)]
            except json.JSONDecodeError as e:
                raise McpError(f"无法解析 MCP 返回: {body[:400]}") from e
        if payload and "id" in payload:
            for m in msgs:
                if m.get("id") == payload["id"]:
                    if "error" in m:
                        raise McpError(f"MCP RPC 错误: {m['error']}")
                    return m
            raise McpError(f"未找到匹配 id={payload['id']} 的响应，收到: {msgs[:2]}")
        return msgs[-1] if msgs else None

    def initialize(self) -> dict:
        res = self._request({
            "jsonrpc": "2.0",
            "id": next(self._ids),
            "method": "initialize",
            "params": {
                "protocolVersion": self.protocol_version,
                "capabilities": {},
                "clientInfo": {"name": "doubao-work-greyline", "version": "1.0"},
            },
        })
        self._request({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}, notification=True)
        self.initialized = True
        assert res is not None
        return res.get("result", {})

    def list_tools(self) -> list[dict]:
        if not self.initialized:
            self.initialize()
        res = self._request({"jsonrpc": "2.0", "id": next(self._ids), "method": "tools/list", "params": {}})
        assert res is not None
        return res.get("result", {}).get("tools", [])

    def call_tool(self, name: str, arguments: dict | None = None) -> dict:
        if not self.initialized:
            self.initialize()
        res = self._request({
            "jsonrpc": "2.0",
            "id": next(self._ids),
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments or {}},
        })
        assert res is not None
        result = res.get("result", {})
        if result.get("isError"):
            raise McpError(f"工具 {name} 报错: {extract_text(result)}")
        return result

    def call_unreal_tool(self, toolset_or_meta: str, arguments: dict | None = None) -> str:
        """调用顶层工具（含官方 tool-search 元工具 list_toolsets/call_tool）并返回拼接文本。"""
        return extract_text(self.call_tool(toolset_or_meta, arguments))


def extract_text(result: dict) -> str:
    parts = []
    for c in result.get("content", []):
        ctype = c.get("type")
        if ctype == "text":
            txt = c.get("text", "")
            # 若 text 内嵌 data:image/...;base64,... 长串，压缩显示避免刷屏
            import re
            txt = re.sub(r"data:image/[a-zA-Z0-9.+-]+;base64,[A-Za-z0-9+/=]{120,}",
                         lambda m: m.group(0)[:60] + f"...[base64 total {len(m.group(0))} chars]", txt)
            parts.append(txt)
        elif ctype in ("image", "audio") and c.get("data"):
            parts.append(f"[{ctype} {c.get('mimeType', '')} base64_chars={len(c['data'])}]")
        else:
            s = json.dumps(c, ensure_ascii=False)
            parts.append(s if len(s) < 2000 else s[:2000] + "...[truncated]")
    if not parts and "structuredContent" in result:
        return json.dumps(result["structuredContent"], ensure_ascii=False)
    return "\n".join(parts)


def save_media_from_result(result: dict, save_dir: str) -> list[str]:
    """把 MCP 返回中的 base64 图片（独立 content 块或嵌在 JSON 文本 data URI 里）落盘为 PNG。"""
    import base64
    import re
    from pathlib import Path

    out_dir = Path(save_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: list[str] = []

    def _write(b64: str, mime: str = "image/png") -> None:
        ext = ".png" if "png" in mime else (".jpg" if ("jpeg" in mime or "jpg" in mime) else ".bin")
        idx = len(saved) + 1
        fp = out_dir / f"mcp_media_{idx:02d}{ext}"
        fp.write_bytes(base64.b64decode(b64))
        saved.append(str(fp.resolve()))

    for c in result.get("content", []):
        if c.get("type") == "image" and c.get("data"):
            _write(c["data"], c.get("mimeType", "image/png"))

    txt = extract_text(result)
    # extract_text 已压缩 data URI，因此直接从原始文本字段扫
    raw_texts = [c.get("text", "") for c in result.get("content", []) if c.get("type") == "text"]
    pat = re.compile(r"data:(image/[a-zA-Z0-9.+-]+);base64,([A-Za-z0-9+/=]{200,})")
    for rt in raw_texts:
        for m in pat.finditer(rt):
            _write(m.group(2), m.group(1))
    return saved


def _self_test() -> int:
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    state = {"notified": False}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
            if body.get("method") == "initialize":
                payload = json.dumps({"jsonrpc": "2.0", "id": body["id"], "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}}})
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Mcp-Session-Id", "test-session-123")
                self.end_headers()
                self.wfile.write(f"event: message\ndata: {payload}\n\n".encode("utf-8"))
            elif body.get("method") == "notifications/initialized":
                assert self.headers.get("Mcp-Session-Id") == "test-session-123", "session header missing on notification"
                state["notified"] = True
                self.send_response(202)
                self.end_headers()
            elif body.get("method") == "tools/list":
                assert self.headers.get("Mcp-Session-Id") == "test-session-123"
                payload = json.dumps({"jsonrpc": "2.0", "id": body["id"], "result": {"tools": [{"name": "list_toolsets"}, {"name": "call_tool"}]}})
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(payload.encode("utf-8"))
            else:
                self.send_response(400)
                self.end_headers()

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        c = UnrealMcpClient(f"http://127.0.0.1:{port}/mcp")
        info = c.initialize()
        tools = c.list_tools()
        assert info.get("protocolVersion") == "2024-11-05"
        assert state["notified"] is True
        assert [t["name"] for t in tools] == ["list_toolsets", "call_tool"]
        try:
            UnrealMcpClient("http://192.168.1.100:8000/mcp")
            raise AssertionError("非本机地址未被拦截")
        except ValueError:
            pass
    finally:
        srv.shutdown()
    print("MCP CLIENT SELF-TEST PASSED (握手/SSE解析/Session头/工具列表/非本机拦截 全部通过)")
    return 0


def main() -> int:
    if "--self-test" in sys.argv:
        return _self_test()
    client = UnrealMcpClient()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list-tools"
    try:
        if cmd == "list-tools":
            print(json.dumps(client.list_tools(), ensure_ascii=False, indent=2))
        elif cmd == "toolsets":
            print(client.call_unreal_tool("list_toolsets", {}))
        elif cmd == "call" and len(sys.argv) >= 3:
            args = json.loads(sys.argv[3]) if len(sys.argv) >= 4 else {}
            print(client.call_unreal_tool(sys.argv[2], args))
        elif cmd == "uetool" and len(sys.argv) >= 4:
            # 用法: python ue_mcp.py uetool <ToolsetFullName> <ToolName> '<json>' [save_dir]
            ts_name, tool_name = sys.argv[2], sys.argv[3]
            args = json.loads(sys.argv[4]) if len(sys.argv) >= 5 and sys.argv[4].strip() else {}
            save_dir = sys.argv[5] if len(sys.argv) >= 6 else ""
            res = client.call_tool("call_tool", {
                "toolset_name": ts_name,
                "tool_name": tool_name,
                "arguments": args,
            })
            out = extract_text(res)
            saved = save_media_from_result(res, save_dir) if save_dir else []
            max_chars = 8000
            print(out[:max_chars] + (f"\n...[text truncated, total {len(out)} chars]" if len(out) > max_chars else ""))
            if saved:
                print("SAVED_MEDIA_FILES:")
                for sp in saved:
                    print("  " + sp)
        else:
            print("未知参数，支持 list-tools | toolsets | call <name> '<json>' | --self-test", file=sys.stderr)
            return 2
    except McpError as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
