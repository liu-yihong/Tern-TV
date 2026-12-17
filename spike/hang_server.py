import socket, time
s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(('127.0.0.1', 8765))
s.listen(5)
conns = []
while True:
    c, _ = s.accept()
    conns.append(c)
    # never respond: mpv stays in the opening state
