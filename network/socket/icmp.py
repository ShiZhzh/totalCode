import socket
import time

def tcp_ping(host_, port_, timeout=1):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)

    try:
        start_time = time.time()
        sock.connect((host_, port_))
        end_time = time.time()
        rtt = (end_time - start_time) * 1000
        print(f"Connected to {host_}:{port_} in {rtt:.2f} ms")
    except socket.timeout:
        print(f"Request timed out")
    except ConnectionRefusedError:
        print(f"Connection refused by {host_}:{port_}")
    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        sock.close()

if __name__ == "__main__":
    host = "www.ust.hk"
    port = 80
    tcp_ping(host, port)