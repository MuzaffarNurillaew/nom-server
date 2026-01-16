import json
from typing import List, Tuple


A = 1
CNAME = 5

class Header:
    id: int = 0
    is_reply: bool = True
    operation_code: int = 0
    authoritativa_answer: bool = False
    truncation: bool = False
    recursion_desired: bool = False
    recursion_available: bool = False
    reserved: int = 0
    response_code: int = 4
    question_count: int = 0
    answer_count: int = 0
    authority_count: int = 0
    additional_count: int = 0
        
    @staticmethod
    def from_bytes(buf: bytes) -> Header:
        res = Header()

        # bits: 0-16
        res.id = Header.get_number_from_2_bytes(buf[0], buf[1])
        
        # bits: 17-24 1|1111|1|1|1
        res.is_reply = bool(buf[2] >> 7)
        res.operation_code = buf[2] >> 3 & 0b1111
        res.authoritativa_answer = bool(buf[2] >> 2 & 0b1)
        res.truncation = bool(buf[2] >> 1 & 0b1)
        res.recursion_desired = bool(buf[2] & 0b1)

        # bits: 25-30 1|111|1111
        p4 = buf[3]
        res.recursion_available = bool(p4 >> 7)
        res.reserved =  p4 >> 4 & 0b111
        res.response_code = p4 & 0b1111

        res.question_count = Header.get_number_from_2_bytes(buf[4], buf[5])
        res.answer_count = Header.get_number_from_2_bytes(buf[6], buf[7])
        res.authority_count = Header.get_number_from_2_bytes(buf[8], buf[9])
        res.additional_count = Header.get_number_from_2_bytes(buf[10], buf[11])

        return res

    @staticmethod
    def get_number_from_2_bytes(b1: int, b2: int) -> int:
        return b1 << 8 | b2
        
    def to_bytes(self) -> bytes:
        current_bit_shift = 96

        current_bit_shift -= 16
        id = self.id << current_bit_shift

        current_bit_shift -= 1
        is_reply = self.is_reply << current_bit_shift
        
        current_bit_shift -= 4
        operation_code = self.operation_code << current_bit_shift

        current_bit_shift -= 1
        authoritativa_answer = self.authoritativa_answer << current_bit_shift

        current_bit_shift -= 1
        truncation = self.truncation << current_bit_shift

        current_bit_shift -= 1
        recursion_desired = self.recursion_desired << current_bit_shift

        current_bit_shift -= 1
        recursion_available = self.recursion_available << current_bit_shift

        current_bit_shift -= 3
        reserved = self.reserved << current_bit_shift

        current_bit_shift -= 4
        response_code = self.response_code << current_bit_shift

        current_bit_shift -= 16
        question_count = self.question_count << current_bit_shift

        current_bit_shift -= 16
        answer_count = self.answer_count << current_bit_shift

        current_bit_shift -= 16
        authority_count = self.authority_count << current_bit_shift

        current_bit_shift -= 16
        additional_count = self.additional_count << current_bit_shift

        res = id | is_reply | operation_code | authoritativa_answer | truncation | recursion_desired | recursion_available | reserved | response_code | question_count | answer_count | authority_count | additional_count

        return res.to_bytes(12, byteorder="big")
    
class Question:
    def __init__(self, name: str, type: int, q_class: int):
        self.name = name
        self.type = type
        self.question_class = q_class

    @staticmethod
    def from_bytes(buf: bytes, start_index: int, q_count: int) -> Tuple[List[Question], int]:
        questions: List[Question] = []
        while len(questions) < q_count:
            question, next_index = Question._parse_single_question(buf, start_index)
            questions.append(question)
            start_index = next_index
        
        return questions, start_index

    @staticmethod
    def _parse_single_question(buf: bytes, start_index: int) -> Tuple[Question, int]:
        curr_len = buf[start_index]
        curr_i = start_index
        domain = ""
        
        while curr_len != 0:
            if curr_i != start_index:
                domain += "."
                
            domain += "".join(list(map(chr, buf[curr_i+1:curr_i+curr_len+1])))
            
            curr_i = curr_i + curr_len + 1
            curr_len = buf[curr_i]

            if curr_len == 0xc0:
                curr_i += 1
                q, _ = Question._parse_single_question(buf, buf[curr_i])
                domain += "." + q.name
                break

        
        type = int.from_bytes(buf[curr_i + 1:curr_i + 3])
        q_class = int.from_bytes(buf[curr_i + 3:curr_i + 5])
        
        return Question(domain, type, q_class), curr_i + 5
        
    def to_bytes(self) -> bytes:
        res = bytes()

        res += encode_domain_parts(self.name)
        
        res += self.type.to_bytes(2, byteorder="big")
        res += self.question_class.to_bytes(2, byteorder="big")

        return res
    
    def __str__(self):
        return f"NAME: {self.name} QCLASS: {self.question_class} QTYPE: {self.type}"

def encode_domain_parts(domain: str) -> bytes:
    res = bytes()
    domain_parts = domain.split(".")
    for part in domain_parts:
        l = len(part)
        res += l.to_bytes(1, byteorder="big") + part.encode()

    zero = 0
    res += zero.to_bytes(1, byteorder="big")
    
    return res
    
class Answer:
    name: str = ""
    type: int = A
    answer_class: int = 1
    ttl: int = 60
    data: bytes = bytes()

    @property
    def length(self):
        return len(self.data)
    
    def to_bytes(self) -> bytes:
        res = bytes()

        res += encode_domain_parts(self.name)
        res += self.type.to_bytes(2, byteorder="big")
        res += self.answer_class.to_bytes(2)
        res += self.ttl.to_bytes(4)

        res += self.length.to_bytes(2)
        
        res += self.data

        return res
    
    @staticmethod
    def from_bytes(buf: bytes, start_index: int, a_count: int) -> Tuple[List[Answer], int]:
        answers: List[Answer] = []
        # g.mu.uz
        # 1g2mu2uz00101
        while len(answers) < a_count:
            answer, next_index = Answer._parse_single_answer(buf, start_index)
            answers.append(answer)
            start_index = next_index
            
        return answers, start_index
    
    @staticmethod
    def _parse_single_answer(buf: bytes, start_index: int) -> Tuple[Answer, int]:
        curr_len = buf[start_index]
        curr_i = start_index
        domain = ""
        res: Answer = Answer()
        
        while curr_len != 0:
            if curr_i != start_index:
                domain += "."
                
            domain += "".join(list(map(chr, buf[curr_i+1:curr_i+curr_len+1])))
            
            curr_i = curr_i + curr_len + 1
            curr_len = buf[curr_i]

        res.name = domain
        res.type = int.from_bytes(buf[curr_i + 1:curr_i + 3])
        res.answer_class = int.from_bytes(buf[curr_i + 3:curr_i + 5])
        res.ttl = int.from_bytes(buf[curr_i + 5:curr_i + 9])
        length = int.from_bytes(buf[curr_i + 9:curr_i + 11])
        res.data = buf[curr_i + 11:curr_i + 11 + length]
        
        return res, curr_i + 11 + length

class DNSRequest:
    header: Header
    questions: List[Question]
    
    def to_bytes(self) -> bytes:
        header_part = self.header.to_bytes()
        questions_part = bytes()
        for i in range(len(self.questions)):
            questions_part += self.questions[i].to_bytes()
            
        return header_part + questions_part
    
    @staticmethod
    def from_bytes(buf: bytes) -> DNSRequest:
        header: Header = Header.from_bytes(buf[:12])
        header.is_reply = False
        header.response_code = 4
        
        questions, _ = Question.from_bytes(buf, 12, header.question_count)
        
        req = DNSRequest()
        req.header = header
        req.questions = questions
        
        return req
    
class DNSResponse:
    header: Header = Header()
    questions: List[Question] = []
    answers: List[Answer] = []
    
    @property
    def answer_count(self) -> int:
        return len(self.answers)
    
    @property
    def question_count(self) -> int:
        return len(self.questions)
    
    def __init__(self, header: Header, questions: List[Question], answers: List[Answer]):
        self.header = header
        self.questions = questions
        self.answers = answers
    
    def to_bytes(self) -> bytes:
        self.header.is_reply = True
        self.header.answer_count = self.answer_count
        self.header.question_count = self.question_count
        
        header_part = self.header.to_bytes()
        questions_part, answers_part = bytes(), bytes()
        for i in range(len(self.questions)):
            questions_part += self.questions[i].to_bytes()
            answers_part += self.answers[i].to_bytes()
            
        return header_part + questions_part + answers_part
        
    @staticmethod
    def from_bytes(buf: bytes) -> DNSResponse:
        header: Header = Header.from_bytes(buf)
        header.is_reply = True
        header.response_code = 4
        
        questions, next_index = Question.from_bytes(buf, 12, header.question_count)
        answers, _ = Answer.from_bytes(buf, next_index, header.question_count)
        
        resp = DNSResponse(header, questions, answers)
        return resp
    
    def __str__(self):
        return f"{self.header.answer_count}"
