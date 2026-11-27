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


class TcpMessengerServer(Thread):
    def __init__(self, bind_address: str, bind_port: int) -> None:
        Thread.__init__(self, name="tcp-messenger-server-thread")
        self.__bind_address: str = bind_address
        self.__bind_port: int = bind_port
        self.__connected_users_cache: dict[str, Socket] = {}
        self.__conversations: list[Conversation] = []
        self.__stop_event: Event = Event()
        self.__server_socket: Socket = None

    def run(self):
    
        if (self.__server_socket is None):
            self.__server_socket = Socket(AF_INET, SOCK_STREAM)
            try:
                self.__server_socket.bind((self.__bind_address, self.__bind_port))
                self.__server_socket.listen(5)
        
    
        while not self.__stop_event.is_set():
            remote_client_socket, _ = self.__server_socket.accept()
        
            # Identificaiton du client (username)
            # Démarrer le connexion cliente dans un thread dédié
            
        
            # Récupérer le message...
            message: Message = None
            # Transférer le message.
            if message:
                self.__forward(message)
            

    def __forward(self, message: Message): 
        # On reherche la conversation de destination.
        filtered_conversations: list[Conversation] = [
            conversation for conversation in self.__conversations if conversation.name == message.destination
        ]
        # Si la conversation est trouvée
        if filtered_conversations:
            conversation: Conversation = filtered_conversations[0]
            try:
                # Pour chaque utilisateur de la conversation
                for user in conversation.users_speakers:
                    if user.username is not message.sender:
                        user_connection: Socket = self.__connected_users_cache.get(user.username)
                        # On lui envoie le message
                        user_connection.send(dumps(message).encode())
                
                
                
            









    
    
    
    
    
    
    
    
    
