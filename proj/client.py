import grpc
import cv2
import threading
import numpy as np
import time
from collections import deque
import interview_pb2
import interview_pb2_grpc



latencies_ms = deque(maxlen=200)


def frame_generator(cap):
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        _, buffer = cv2.imencode(".jpg", frame)

        yield interview_pb2.VideoFrame(
            data=buffer.tobytes(),
            timestamp_ns=time.perf_counter_ns()
        )


def receive_frames(stub, cap):
    responses = stub.VideoChat(frame_generator(cap))

    for response in responses:
        now_ns = time.perf_counter_ns()
        latency_ms = (now_ns - response.timestamp_ns) / 1_000_000
        latencies_ms.append(latency_ms)

        avg_latency = sum(latencies_ms) / len(latencies_ms)

        print(
            f"[Client1] Latency: {latency_ms:.2f} ms | "
            f"Avg: {avg_latency:.2f} ms"
        )

        nparr = np.frombuffer(response.data, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        cv2.imshow("Remote Video (Client1)", frame)
        cv2.waitKey(1)


def main():
    cap = cv2.VideoCapture(0)

    channel = grpc.insecure_channel("localhost:50051")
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

        cv2.imshow("My Camera (Client1)", frame)
        if cv2.waitKey(1) & 0xFF == 27:
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
