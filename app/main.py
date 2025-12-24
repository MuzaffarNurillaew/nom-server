import socket

HOST = "127.0.0.1"
PORT = 2053

def main():
    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_socket.bind((HOST, PORT))
    print(f"DNS server is listening on {HOST}:{PORT}")
    while True:
        try:
            buf, source = udp_socket.recvfrom(512)
            header = "000001001101001010000000000000000000000000000000000000000000000000000000000000000000000000000000"
            response = int(header, 2).to_bytes(12, byteorder="big")
    
            udp_socket.sendto(response, source)
        except Exception as e:
            print(f"Error receiving data: {e}")
            break


if __name__ == "__main__":
    main()
