import socket

try:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('localhost', 1234))
        print('Bind to 1234 port successfully')
        s.listen()
        print('Listening for connections...')
        conn, addr = s.accept()
        with conn:
            print('Connected by', addr)
            while True:
                data = conn.recv(1024)
                if not data:
                    break
                print(f'Received: {data.decode()}')
                conn.sendall(data)
except Exception as e:
    print(f'An error occurred: {e}')