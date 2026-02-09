import grpc
from concurrent import futures
import interview_pb2
import interview_pb2_grpc


class InterviewService(interview_pb2_grpc.InterviewServiceServicer):
    def VideoChat(self, request_iterator, context):
        for frame in request_iterator:
            # Echo frame back unchanged (includes timestamp)
            yield frame


def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    interview_pb2_grpc.add_InterviewServiceServicer_to_server(
        InterviewService(), server
    )
    server.add_insecure_port("localhost:50051")
    server.start()
    print("gRPC Server running on port 50051")
    server.wait_for_termination()


if __name__ == "__main__":
    serve()
