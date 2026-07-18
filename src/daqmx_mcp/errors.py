from __future__ import annotations

from daqmx_mcp.models.domain import ErrorInfo


class DaqmxMcpError(Exception):
    def __init__(self, info: ErrorInfo):
        self.info = info
        super().__init__(info.message)


def safety_error(code: str, message: str, **details: object) -> DaqmxMcpError:
    return DaqmxMcpError(
        ErrorInfo(
            code=code,
            message=message,
            category="safety",
            details=details,
            suggested_actions=["Review the request and the configured allowlists/limits; do not bypass the limit."],
        )
    )


def translate_exception(exc: Exception, operation: str) -> ErrorInfo:
    if isinstance(exc, DaqmxMcpError):
        return exc.info
    daq_code = getattr(exc, "error_code", None)
    text = str(exc)
    if daq_code is not None:
        category = "daqmx"
        code = "DAQMX_ERROR"
        actions = [
            "Use explain_daqmx_error with this code and message.",
            "Verify device, channel, wiring, and NI-DAQmx configuration in NI MAX.",
        ]
    else:
        category = "backend"
        code = "BACKEND_ERROR"
        actions = ["Call get_server_status and verify the selected backend and dependencies."]
    return ErrorInfo(
        code=code,
        message=f"{operation} failed",
        category=category,
        daqmx_error_code=int(daq_code) if daq_code is not None else None,
        daqmx_message=text if daq_code is not None else None,
        details={"exception_type": type(exc).__name__},
        suggested_actions=actions,
    )
