import grpc
import cv2
import threading
import numpy as np
import interview_pb2
import interview_pb2_grpc

def frame_generator(cap):
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        _, buffer = cv2.imencode('.jpg', frame)
        yield interview_pb2.VideoFrame(data=buffer.tobytes())

def receive_frames(stub, cap):
    responses = stub.VideoChat(frame_generator(cap))
    for response in responses:
        nparr = np.frombuffer(response.data, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        cv2.imshow("Remote Video (Echo)", frame)
        cv2.waitKey(1)

def main():
    cap = cv2.VideoCapture(0)

    channel = grpc.insecure_channel('localhost:50051')
    stub = interview_pb2_grpc.InterviewServiceStub(channel)

    # Thread to receive echoed frames
    threading.Thread(
        target=receive_frames, args=(stub, cap), daemon=True
    ).start()

    # Local camera preview
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        cv2.imshow("My Camera", frame)
        if cv2.waitKey(1) & 0xFF == 27:  # ESC
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
