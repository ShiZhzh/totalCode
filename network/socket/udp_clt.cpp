#include <iostream>
#include <string>
#include <winsock2.h>
#include <ws2tcpip.h>

#pragma comment(lib, "ws2_32.lib")  // Link with Winsock library

#define PORT 8081
#define BUFFER_SIZE 1024
#define SERVER_IP "127.0.0.1"  // Change to the server's IP if connecting remotely

int main() {
    WSADATA wsaData;
    auto sock = INVALID_SOCKET;
    sockaddr_in server_addr{};
    char buffer[BUFFER_SIZE] = {0};
    
    // Initialize Winsock
    if (WSAStartup(MAKEWORD(2, 2), &wsaData) != 0) {
        std::cerr << "WSAStartup failed: " << WSAGetLastError() << std::endl;
        return -1;
    }
    
    // Create socket
    if ((sock = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP)) == INVALID_SOCKET) {  // SOCK_DGRAM for UDP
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
    
    std::cout << "UDP Client started. Server at " << SERVER_IP << ":" << PORT << std::endl;
    std::cout << "Type 'quit' to exit the client.\n" << std::endl;
    
    // Communication loop
    std::string message;
    while (true) {
        std::cout << "Enter message: ";
        std::getline(std::cin, message);
        
        if (message == "quit") {
            std::cout << "Exiting client..." << std::endl;
            break;
        }
        
        // Set optional timeout for recvfrom
        DWORD timeout = 5000;  // 5 seconds timeout
        if (setsockopt(sock, SOL_SOCKET, SO_RCVTIMEO, reinterpret_cast<const char *>(&timeout), sizeof(timeout)) == SOCKET_ERROR) {
            std::cerr << "Error setting socket options: " << WSAGetLastError() << std::endl;
        }
        
        // Send message to server
        if (sendto(sock, message.c_str(), static_cast<int>(message.length()), 0,
                  reinterpret_cast<sockaddr *>(&server_addr), sizeof(server_addr)) == SOCKET_ERROR) {
            std::cerr << "Error sending message: " << WSAGetLastError() << std::endl;
            continue;
        }
        
        // Clear buffer
        memset(buffer, 0, BUFFER_SIZE);
        
        // Receive response from server
        int server_addr_len = sizeof(server_addr);
        const int bytes_received = recvfrom(sock, buffer, BUFFER_SIZE - 1, 0,
                                   reinterpret_cast<struct sockaddr *>(&server_addr), &server_addr_len);
        
        if (bytes_received == SOCKET_ERROR) {
            int error = WSAGetLastError();
            if (error == WSAETIMEDOUT) {
                std::cerr << "Timeout waiting for server response" << std::endl;
            } else {
                std::cerr << "Error receiving response: " << error << std::endl;
            }
            continue;
        }
        
        std::cout << "Server response: " << buffer << std::endl;
    }
    
    // Close socket and clean up Winsock
    closesocket(sock);
    WSACleanup();
    
    return 0;
}