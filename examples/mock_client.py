"""Direct service example; MCP clients should normally call the exposed tools."""

from daqmx_mcp.backends import MockDaqBackend
from daqmx_mcp.config import ServerConfig
from daqmx_mcp.models.domain import AnalogAcquisitionRequest
from daqmx_mcp.service import DaqmxService

service = DaqmxService(ServerConfig(), MockDaqBackend())
result = service.acquire(
    AnalogAcquisitionRequest(
        device="MockDev1",
        channels=["MockDev1/ai0"],
        sample_rate_hz=1000,
        sample_count=1000,
        minimum_voltage=-5,
        maximum_voltage=5,
    )
)
print(result.model_dump_json(indent=2))
