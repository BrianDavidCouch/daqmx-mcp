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


def output_cleanup_error(cleanup: Exception, original: BaseException | None = None) -> DaqmxMcpError:
    cleanup_code = getattr(cleanup, "error_code", None)
    original_code = getattr(original, "error_code", None) if original is not None else None
    details: dict[str, str | int | None] = {
        "cleanup_exception_type": type(cleanup).__name__,
        "original_exception_type": type(original).__name__ if original is not None else None,
        "original_daqmx_error_code": int(original_code) if original_code is not None else None,
        "original_message": str(original) if original is not None else None,
    }
    return DaqmxMcpError(
        ErrorInfo(
            code="OUTPUT_SAFE_STATE_FAILED",
            message="output operation ended but the configured safe state could not be confirmed",
            category="output_cleanup",
            daqmx_error_code=int(cleanup_code) if cleanup_code is not None else None,
            daqmx_message=str(cleanup),
            details=details,
            suggested_actions=[
                "Treat the physical output state as unknown and make the system safe outside this process.",
                "Disconnect or disable the load using an independently reviewed emergency procedure.",
                "Inspect the NI-DAQmx error before attempting another output operation.",
            ],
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
