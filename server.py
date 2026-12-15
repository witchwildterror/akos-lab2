import fcntl
import os
import time
from contextlib import contextmanager

CHANNEL = "/tmp/channel.txt"

PAUSE = 0.05


@contextmanager
def locked(fd):
    fcntl.flock(fd, fcntl.LOCK_EX)
    try:
        yield
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)


def read_message(fd):
    os.lseek(fd, 0, os.SEEK_SET)
    data = os.read(fd, 1024)
    return data.decode("utf-8", errors="replace").strip()


def write_message(fd, message):
    os.ftruncate(fd, 0)
    os.lseek(fd, 0, os.SEEK_SET)
    os.write(fd, (message + "\n").encode("utf-8"))


def main():
    fd = os.open(CHANNEL, os.O_RDWR | os.O_CREAT, 0o666)

    try:
        with locked(fd):
            os.ftruncate(fd, 0)

        print("Сервер запущен. Ожидание запросов...", flush=True)

        while True:
            with locked(fd):
                message = read_message(fd)

                if not message or message.startswith("S:"):
                    pass

                elif not message.startswith("C:"):
                    print(f"2.2: неверный формат: {message!r}", flush=True)
                    write_message(fd, "S:error: неверный формат запроса")

                else:
                    request = message[2:].strip()

                    print(f"2.1: обработка запроса {request!r}", flush=True)

                    if request.lower() == "ping":
                        write_message(fd, "S:pong")
                        print("3: отправлен ответ 'pong'", flush=True)
                    else:
                        write_message(fd, "S:error: неизвестный запрос")
                        print("2.2: неизвестный запрос, отправлено сообщение об ошибке", flush=True)

            time.sleep(PAUSE)

    except KeyboardInterrupt:
        print("\nСервер остановлен")

    finally:
        os.close(fd)


if __name__ == "__main__":
    main()
