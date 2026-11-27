from dataclasses import dataclass
from socket import socket as Socket, SOCK_STREAM, AF_INET  # TCP/IPv4
from json import loads, dumps
from threading import Event, Thread


@dataclass(frozen=True)
class Message:
    timestamp: int
    sender: str
    destination: str
    content: str


@dataclass(frozen=True)
class UserSpeaker:
    username: str


@dataclass
class Conversation:
    name: str
    users_speakers: list[UserSpeaker]
    messages: list[Message]


class RemoteConnection(Thread):
    def __init__(
        self,
        client_socket: Socket,
        username_callback: callable,
        forward_callback: callable,
    ):
        Thread.__init__(self)
        self.__client_socket: Socket = client_socket
        self.__forward_callback: callable = forward_callback

        self.__on_username_set: callable | None = username_callback
        self.__on_send_message: callable | None = forward_callback
        self.__on_disconnect: callable | None = None
        # Stop Event
        self.__stop_event: Event = Event()

    def run(self):
        # Récupérer l'username du client. # .recv(...)
        try:
            username = self.__client_socket.recv(2048).decode()
            username = username.strip()
            if self.__on_username_set:
                self.__on_username_set(username, self.__client_socket)

            while not self.__stop_event.is_set():
                message_as_bytes: bytes = self.__client_socket.recv(4096)
                print(f"Message: {message_as_bytes}")
                if message_as_bytes:
                    data = loads(message_as_bytes.decode())  # bytes -> str -> Message
                    message: Message = Message(**data)

                    if self.__on_send_message:
                        self.__on_send_message(message)

        except Exception as e:
            print(e)
            self.__client_socket.close()


class TcpMessengerServer(Thread):
    def __init__(self, bind_address: str, bind_port: int) -> None:
        Thread.__init__(self, name="tcp-messenger-server-thread")
        self.__bind_address: str = bind_address
        self.__bind_port: int = bind_port
        self.__connected_users_cache: dict[str, Socket] = {}
        self.__conversations: list[Conversation] = []
        self.__stop_event: Event = Event()
        self.__server_socket: Socket = None

    def __cache_user_connection(self, username: str, client_socket: Socket):
        self.__connected_users_cache[username] = client_socket

        if not self.__conversations:
            conversation = Conversation("test", [], [])
            self.__conversations.append(conversation)

        conversation = self.__conversations[0]
        conversation.users_speakers.append(UserSpeaker(username))

    def run(self):
        if self.__server_socket is None:
            self.__server_socket = Socket(AF_INET, SOCK_STREAM)
            try:
                self.__server_socket.bind((self.__bind_address, self.__bind_port))
                self.__server_socket.listen(5)

            except:
                pass

        while not self.__stop_event.is_set():
            remote_client_socket, _ = self.__server_socket.accept()

            # Identificaiton du client (username)
            # Démarrer le connexion cliente dans un thread dédié
            connection: RemoteConnection = RemoteConnection(
                client_socket=remote_client_socket,
                forward_callback=self.__forward,
                username_callback=self.__cache_user_connection,
            )
            connection.start()

    def __forward(self, message: Message):
        # On reherche la conversation de destination.
        filtered_conversations: list[Conversation] = [
            conversation
            for conversation in self.__conversations
            if conversation.name == message.destination
        ]
        # Si la conversation est trouvée
        if filtered_conversations:
            conversation: Conversation = filtered_conversations[0]
            try:
                # Pour chaque utilisateur de la conversation
                for user in conversation.users_speakers:
                    if user.username != message.sender:
                        user_connection: Socket = self.__connected_users_cache.get(
                            user.username
                        )
                        # On lui envoie le message
                        user_connection.send(dumps(message.__dict__).encode())
            except Exception as e:
                print(e)


class TcpMessengerClient(Thread):
    def __init__(self, server_ip: str, server_port: int):
        Thread.__init__(self, name="tcp-messenger-client-thread")
        self.__server_ip: str = server_ip
        self.__server_port: int = server_port
        self.__socket: Socket = None
        self.__username: str | None = None
        self.__stop_event: Event = Event()

    def connect(self, username: str):
        self.__username = username
        try:
            self.__socket = Socket(AF_INET, SOCK_STREAM)
            self.__socket.connect((self.__server_ip, self.__server_port))
            self.__socket.send(username.encode())
        except:
            pass

    def send_message(self, conversation_name: str, message_content: str):
        message: Message = Message(
            0, self.__username, conversation_name, message_content
        )

        message_as_bytes: bytes = dumps(message.__dict__).encode()

        try:
            print("1")
            self.__socket.send(message_as_bytes)
            print("2")
        except:
            self.__socket.close()

    def run(self):
        while not self.__stop_event.is_set():
            try:
                received_message_as_bytes: bytes = self.__socket.recv(4096)
                if received_message_as_bytes:
                    data = loads(received_message_as_bytes.decode())
                    message: Message = Message(**data)
                    print(f"{message.sender}: {message.content}")

            except TimeoutError:
                pass
            except:
                self.__stop_event.set()


def start_server():
    server = TcpMessengerServer("127.0.0.1", 4466)
    server.start()
    server.join()


def start_client():
    client = TcpMessengerClient("127.0.0.1", 4466)
    username = input("Ton username: ")
    client.connect(username)
    client.start()
    while True:
        message = input("Votre message: ")
        client.send_message("test", message)
