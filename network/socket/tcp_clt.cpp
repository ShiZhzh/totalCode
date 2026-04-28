#include <iostream>
#include <string>
#include <winsock2.h>
#include <ws2tcpip.h>

#pragma comment(lib, "ws2_32.lib")  // Link with Winsock library

#define PORT 8080
#define BUFFER_SIZE 1024
#define SERVER_IP "127.0.0.1"  // Change to the server's IP if connecting remotely

int main() {
    WSADATA wsaData;
    auto sock = INVALID_SOCKET;
    sockaddr_in server_addr{};
    char buffer[BUFFER_SIZE] = {};

    // Initialize Winsock
    if (WSAStartup(MAKEWORD(2, 2), &wsaData) != 0) {
        std::cerr << "WSAStartup failed: " << WSAGetLastError() << std::endl;
        return -1;
    }

    // Create socket
    if ((sock = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP)) == INVALID_SOCKET) {
        std::cerr << "Socket creation failed: " << WSAGetLastError() << std::endl;
        WSACleanup();
        return -1;
    }

    // Set up server address
    memset(&server_addr, 0, sizeof(server_addr));
    server_addr.sin_family = AF_INET;
    server_addr.sin_port = htons(PORT);

    // Convert IPv4 and IPv6 addresses from text to binary form
    if (inet_pton(AF_INET, SERVER_IP, &server_addr.sin_addr) <= 0) {
        std::cerr << "Invalid address/ Address not supported" << std::endl;
        closesocket(sock);
        WSACleanup();
        return -1;
    }

    // Connect to server
    if (connect(sock, reinterpret_cast<sockaddr *>(&server_addr), sizeof(server_addr)) == SOCKET_ERROR) {
        std::cerr << "Connection failed: " << WSAGetLastError() << std::endl;
        closesocket(sock);
        WSACleanup();
        return -1;
    }

    std::cout << "Connected to server at " << SERVER_IP << ":" << PORT << std::endl;
    std::cout << "Type 'quit' to exit the client.\n" << std::endl;

    // Communication loop
    std::string message;
    while (true) {
        std::cout << "Enter message: ";
        std::getline(std::cin, message);

        if (message == "quit") {
            std::cout << "Disconnecting from server..." << std::endl;
            break;
        }

        // Send message to server
        if (send(sock, message.c_str(), static_cast<int>(message.length()), 0) == SOCKET_ERROR) {
            std::cerr << "Error sending message: " << WSAGetLastError() << std::endl;
            break;
        }

        // Clear buffer
        memset(buffer, 0, BUFFER_SIZE);

        // Receive response from server
        if (const int bytes_received = recv(sock, buffer, BUFFER_SIZE - 1, 0); bytes_received <= 0) {
            if (bytes_received == 0) {
                std::cout << "Server closed connection" << std::endl;
            } else {
                std::cerr << "Error receiving response: " << WSAGetLastError() << std::endl;
            }
            break;
        }

        std::cout << "Server response: " << buffer << std::endl;
    }

    // Close socket and clean up Winsock
    closesocket(sock);
    WSACleanup();
    
    return 0;
}