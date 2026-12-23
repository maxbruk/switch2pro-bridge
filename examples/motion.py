"""Send a synthetic USB motion sample through the real DSU server on loopback."""

import math
import socket
import struct

from constants import BTN_A, REPORT_ID_COMMON
from dsu_server import DSU_PROTOCOL_VERSION, MSG_TYPE_DATA, DsuServer, calculate_dsu_crc32
from report_parser import parse_input_report


def main() -> None:
    report = bytearray(64)
    report[0] = REPORT_ID_COMMON
    struct.pack_into("<I", report, 5, BTN_A)
    report[11:17] = bytes.fromhex("00 08 80 00 08 80")
    struct.pack_into("<Ih6h", report, 43, 500000, 0, 0, 0, 4096, 1474, 0, 0)
    state = parse_input_report(bytes(report), has_report_id=True)
    if state is None or not state.has_motion or not state.a:
        raise ValueError("The USB sample did not decode correctly")

    server = DsuServer(port=0)
    if not server.start():
        raise OSError("Could not bind a loopback socket")
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as client:
            client.settimeout(2)
            request = bytearray(28)
            struct.pack_into("<4sHHIII", request, 0, b"DSUC", DSU_PROTOCOL_VERSION, 12, 0, 1, MSG_TYPE_DATA)
            struct.pack_into("<I", request, 8, calculate_dsu_crc32(request))
            client.sendto(request, (server.host, server.port))
            if not server.wait_for_subscriber(timeout=2):
                raise TimeoutError("No DSU subscription received")
            server.update_state(state)
            packet, _ = client.recvfrom(1024)
    finally:
        server.stop()

    if len(packet) != 100 or packet[:4] != b"DSUS":
        raise ValueError("Unexpected DSU data packet")
    if calculate_dsu_crc32(packet) != struct.unpack_from("<I", packet, 8)[0]:
        raise ValueError("DSU checksum mismatch")
    _, _, az, gx, _, _ = struct.unpack_from("<6f", packet, 76)
    if not math.isclose(az, 1.0, abs_tol=0.01) or not math.isclose(gx, 90.0, abs_tol=0.5):
        raise ValueError("Motion scaling changed")
    print(f"USB {len(report)} bytes -> DSU {len(packet)} bytes | CRC32 OK")
    print(f"Acceleration Z {az:.2f} g | Gyroscope X {gx:.1f} deg/s")


if __name__ == "__main__":
    main()
