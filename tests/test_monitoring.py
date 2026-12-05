from __future__ import annotations

from monitoring.battery import parse_battery
from monitoring.cpu import calculate_cpu_usage, parse_cpu_stat
from monitoring.memory import memory_usage
from monitoring.network import calculate_speeds, parse_proc_net_dev
from monitoring.processes import parse_ps
from monitoring.storage import parse_df
from monitoring.thermal import parse_thermal_dump


def test_cpu_usage_calculation() -> None:
    previous = parse_cpu_stat("cpu  100 0 50 50 10 0 0 0 0 0")
    current = parse_cpu_stat("cpu  150 0 60 100 10 0 0 0 0 0")

    usage = calculate_cpu_usage(previous, current)

    assert usage is not None
    assert 54 <= usage <= 55


def test_memory_usage_distinguishes_available_and_free() -> None:
    text = """MemTotal:       8000 kB
MemFree:         1000 kB
MemAvailable:    3000 kB
Buffers:          500 kB
Cached:          2000 kB
SwapTotal:       1000 kB
SwapFree:         400 kB
"""

    result = memory_usage(text)

    assert result["used_kb"] == 5000
    assert result["used_percent"] == 62.5
    assert result["swap_used_kb"] == 600


def test_battery_temperature_is_converted_to_celsius() -> None:
    result = parse_battery(
        "level: 72\nstatus: 2\ntemperature: 325\nvoltage: 4200\nhealth: 2\nplugged: 1\n"
    )

    assert result["level"] == 72
    assert result["temperature_c"] == 32.5
    assert result["voltage_mv"] == 4200
    assert result["status"] == "Charging"
    assert result["health"] == "Good"
    assert result["source"] == "AC"


def test_network_speed_uses_counter_delta() -> None:
    previous = parse_proc_net_dev("eth0: 1000 0 0 0 0 0 0 0 500 0 0 0 0 0 0 0\n")
    current = parse_proc_net_dev("eth0: 1100 0 0 0 0 0 0 0 550 0 0 0 0 0 0 0\n")

    speeds = calculate_speeds(previous, current, 2.0)

    assert speeds["eth0"]["download_bps"] == 50
    assert speeds["eth0"]["upload_bps"] == 25


def test_process_parser_handles_android_ps_header() -> None:
    text = """USER PID PPID VSZ RSS WCHAN ADDR S NAME
shell 1234 1 50000 1000 0 0 S com.android.shell
"""

    processes = parse_ps(text)

    assert len(processes) == 1
    assert processes[0].pid == 1234
    assert processes[0].name == "com.android.shell"


def test_storage_and_thermal_parsers_return_real_labels() -> None:
    storage = parse_df("Filesystem 1K-blocks Used Available Use% Mounted on\n/dev/block 1000 400 600 40% /data\n")
    thermal = parse_thermal_dump("Name\tTemperature\ncpu-thermal\t45000\n")

    assert storage[0]["mounted_on"] == "/data"
    assert thermal[0]["name"] == "cpu-thermal"
