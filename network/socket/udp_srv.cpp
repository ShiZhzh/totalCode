#include <iostream>
#include <string>
#include <winsock2.h>
#include <ws2tcpip.h>

#pragma comment(lib, "ws2_32.lib")  // Link with Winsock library

#define PORT 8081
#define BUFFER_SIZE 1024

[[noreturn]] int main() {
    WSADATA wsaData;
    auto server_fd = INVALID_SOCKET;
    sockaddr_in server_addr{}, client_addr{};
    char buffer[BUFFER_SIZE];
    
    // Initialize Winsock
    if (WSAStartup(MAKEWORD(2, 2), &wsaData) != 0) {
        std::cerr << "WSAStartup failed: " << WSAGetLastError() << std::endl;
        return -1;
    }
    
    // Creating socket file descriptor
    if ((server_fd = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP)) == INVALID_SOCKET) {  // SOCK_DGRAM for UDP
        std::cerr << "Socket creation failed: " << WSAGetLastError() << std::endl;
        WSACleanup();
        return -1;
    }
    
    // Initialize server address structure
    memset(&server_addr, 0, sizeof(server_addr));
    memset(&client_addr, 0, sizeof(client_addr));
    
    // Setting up server address
    server_addr.sin_family = AF_INET;
    server_addr.sin_addr.s_addr = INADDR_ANY;
    server_addr.sin_port = htons(PORT);
    
    // Bind the socket to server address
    if (bind(server_fd, reinterpret_cast<sockaddr *>(&server_addr), sizeof(server_addr)) == SOCKET_ERROR) {
        std::cerr << "Bind failed: " << WSAGetLastError() << std::endl;
        closesocket(server_fd);
        WSACleanup();
        return -1;
    }
    
    std::cout << "UDP Server listening on port " << PORT << "..." << std::endl;
    
    // Main loop for handling client requests
    while (true) {
        int client_addr_len = sizeof(client_addr);
        memset(buffer, 0, BUFFER_SIZE);
        
        // Receive message from client
        const int bytes_received = recvfrom(server_fd, buffer, BUFFER_SIZE - 1, 0,
                                     reinterpret_cast<struct sockaddr *>(&client_addr), &client_addr_len);
        if (bytes_received == SOCKET_ERROR) {
            std::cerr << "Error receiving data: " << WSAGetLastError() << std::endl;
            continue;
        }
        
        // Get client information
        char client_ip[INET_ADDRSTRLEN];
        inet_ntop(AF_INET, &client_addr.sin_addr, client_ip, sizeof(client_ip));
        const int client_port = ntohs(client_addr.sin_port);
        
        std::cout << "Received from " << client_ip << ":" << client_port 
                  << " - " << buffer << std::endl;
        
        // Prepare response message
        std::string response = "UDP Server Echo: ";
        response += buffer;
        
        // Send response to client
        if (sendto(server_fd, response.c_str(), static_cast<int>(response.length()), 0,
                  reinterpret_cast<sockaddr *>(&client_addr), client_addr_len) == SOCKET_ERROR) {
            std::cerr << "Error sending response: " << WSAGetLastError() << std::endl;
        }
    }
    
    // Close socket and clean up Winsock
    closesocket(server_fd);
    WSACleanup();
    
    return 0;
}