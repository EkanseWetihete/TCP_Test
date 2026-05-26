import json
import socket
import socketserver
from typing import Any

from components.smtp_mailer import EmailSendError, SmtpMailer


MAX_REQUEST_BYTES = 1024 * 1024


class TcpMailRequestHandler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        raw_request = self.rfile.readline(MAX_REQUEST_BYTES + 1)
        if len(raw_request) > MAX_REQUEST_BYTES:
            self.write_response({"ok": False, "error": "Request is too large."})
            return

        try:
            payload = json.loads(raw_request.decode("utf-8"))
            to_email = str(payload.get("to") or self.server.default_to).strip()
            subject = str(payload.get("subject") or "TCP email test")
            body = str(payload.get("body") or "Hello from the local TCP email server.")

            if not to_email:
                raise ValueError("Recipient is required. Set DEFAULT_TO or pass a 'to' value.")

            self.server.mailer.send_email(
                to_email=to_email,
                subject=subject,
                body=body,
            )
            self.write_response({"ok": True, "message": f"Email sent to {to_email}."})
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            self.write_response({"ok": False, "error": f"Invalid JSON request: {exc}"})
        except (EmailSendError, OSError, ValueError) as exc:
            self.write_response({"ok": False, "error": str(exc)})

    def write_response(self, response: dict[str, Any]) -> None:
        self.wfile.write(json.dumps(response).encode("utf-8") + b"\n")


class TcpMailServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(
        self,
        server_address: tuple[str, int],
        mailer: SmtpMailer,
        default_to: str,
    ) -> None:
        super().__init__(server_address, TcpMailRequestHandler)
        self.mailer = mailer
        self.default_to = default_to


def send_tcp_request(host: str, port: int, payload: dict[str, Any]) -> dict[str, Any]:
    with socket.create_connection((host, port), timeout=10) as sock:
        request = json.dumps(payload).encode("utf-8") + b"\n"
        sock.sendall(request)

        with sock.makefile("rb") as response_file:
            raw_response = response_file.readline(MAX_REQUEST_BYTES)

    if not raw_response:
        return {"ok": False, "error": "TCP server closed without a response."}

    return json.loads(raw_response.decode("utf-8"))