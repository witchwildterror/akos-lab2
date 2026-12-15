import fcntl
import os
import sys
import time
from contextlib import contextmanager

CHANNEL = "/tmp/channel.txt"

TIMEOUT = 5.0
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
        while True:
            request = input("\nЗапрос: ").strip()

            if request.lower() in ("exit", "quit"):
                print("Клиент завершил работу")
                break

            if not request:
                print("Пустой запрос")
                continue

            sent_message = f"C:{request}"

            print(f"1: отправка запроса {request!r}", flush=True)

            with locked(fd):
                write_message(fd, sent_message)

            print("2: ожидание ответа...", flush=True)
            deadline = time.monotonic() + TIMEOUT

            while True:
                with locked(fd):
                    response = read_message(fd)

                if response.startswith("S:"):
                    answer = response[2:]

                    print(f"3: получен ответ {answer!r}", flush=True)

                    if answer == "pong":
                        print("4: получен pong, запрос выполнен.")
                    else:
                        print(f"4: сервер сообщил: {answer}")

                    break

                if response not in ("", sent_message):
                    print(f"Получены некорректные данные: {response!r}")
                    break

                if time.monotonic() >= deadline:
                    print("Сервер не ответил, можно ввести следующий запрос")
                    break

                time.sleep(PAUSE)

    except (KeyboardInterrupt, EOFError):
        print("\nКлиент остановлен.")

    except OSError as error:
        print(f"Ошибка работы с файлом: {error}", file=sys.stderr)

    finally:
        os.close(fd)


if __name__ == "__main__":
    main()
