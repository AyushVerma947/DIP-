import grpc
import cv2
import threading
import numpy as np
import time
from collections import deque
import interview_pb2
import interview_pb2_grpc


SERVER_ADDRESS = "localhost:50051"

CHANNEL_OPTIONS = [
    ("grpc.max_send_message_length", 50 * 1024 * 1024),
    ("grpc.max_receive_message_length", 50 * 1024 * 1024),
    ("grpc.keepalive_time_ms", 10000),
    ("grpc.keepalive_timeout_ms", 5000),
]

latencies_ms = deque(maxlen=200)


def frame_generator(cap):
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        _, buffer = cv2.imencode(".jpg", frame)

        yield interview_pb2.VideoFrame(
            data=buffer.tobytes(),
            timestamp_ns=time.perf_counter_ns()
        )


def receive_frames(stub, cap):
    try:
        responses = stub.VideoChat(frame_generator(cap))

        for response in responses:
            now_ns = time.perf_counter_ns()
            latency_ms = (now_ns - response.timestamp_ns) / 1_000_000
            latencies_ms.append(latency_ms)

            avg_latency = sum(latencies_ms) / len(latencies_ms)

            print(
                f"[Client2] Latency: {latency_ms:.2f} ms | "
                f"Avg: {avg_latency:.2f} ms"
            )

            nparr = np.frombuffer(response.data, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            cv2.imshow("Remote Video (Client2)", frame)
            cv2.waitKey(1)

    except grpc.RpcError as e:
        print(f"gRPC error: {e}")


def create_custom_channel():
    return grpc.insecure_channel(
        SERVER_ADDRESS,
        options=CHANNEL_OPTIONS
    )


def main():
    cap = cv2.VideoCapture(0)

    channel = create_custom_channel()
    stub = interview_pb2_grpc.InterviewServiceStub(channel)

    threading.Thread(
        target=receive_frames,
        args=(stub, cap),
        daemon=True
    ).start()

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        cv2.imshow("My Camera (Client2)", frame)
        if cv2.waitKey(1) & 0xFF == 27:
            break

    cap.release()
    cv2.destroyAllWindows()
    channel.close()


if __name__ == "__main__":
    main()
