import json
import socket, _socket
import ctypes

from app.models import Answer, Header, Question

HOST = "127.0.0.1"
PORT = 2053

def main():
    udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_socket.bind((HOST, PORT))
    print(f"DNS server is listening on {HOST}:{PORT}")
    while True:
        try:
            buf, source = udp_socket.recvfrom(512)
            
            header: Header = Header.from_bytes(buf[:12])
            header.is_reply = True
            header.response_code = 4
            header.answer_count = 1
            header_part = header.to_bytes()

            question = Question()
            question.name = "codecrafters.io"
            question_part = question.to_bytes()
            
            answer = Answer()
            answer.name = question.name
            answer.data = "8.8.8.8"
            answer_part = answer.to_bytes()

            response = header_part + question_part + answer_part
            udp_socket.sendto(response, source)
        except Exception as e:
            print(f"Error receiving data: {e}")
            # break
            raise


if __name__ == "__main__":
    main()
