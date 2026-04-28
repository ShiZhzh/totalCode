#include <iostream>
#include <string>
#include <winsock2.h>
#include <ws2tcpip.h>
#include <vector>
#include <thread>
#include <mutex>

#pragma comment(lib, "ws2_32.lib")  // Link with Winsock library

#define PORT 8080
#define BUFFER_SIZE 1024

std::mutex cout_mutex;

// Function to handle client connections
void handle_client(const SOCKET client_socket, const sockaddr_in client_addr) {
    char buffer[BUFFER_SIZE] = {0};
    char client_ip[INET_ADDRSTRLEN];
    inet_ntop(AF_INET, &(client_addr.sin_addr), client_ip, INET_ADDRSTRLEN);

    {
        std::lock_guard<std::mutex> lock(cout_mutex);
        std::cout << "New connection from " << client_ip << ":" << ntohs(client_addr.sin_port) << std::endl;
    }

    while (true) {
        // Clear buffer
        memset(buffer, 0, BUFFER_SIZE);

        // Receive message from client
        if (const int bytes_received = recv(client_socket, buffer, BUFFER_SIZE - 1, 0); bytes_received <= 0) {
            if (bytes_received == 0) {
                // Connection closed by client
                {
                    std::lock_guard lock(cout_mutex);
                    std::cout << "Client " << client_ip << " disconnected" << std::endl;
                }
            } else {
                // Error in recv
                {
                    std::lock_guard lock(cout_mutex);
                    std::cerr << "recv() failed: " << WSAGetLastError() << std::endl;
                }
            }
            break;
        }

        {
            std::lock_guard lock(cout_mutex);
            std::cout << "Received from client: " << buffer << std::endl;
        }

        // Process the message (here we just echo it back)
        std::string response = "Server echo: ";
        response += buffer;

        // Send response back to client
        if (send(client_socket, response.c_str(), static_cast<int>(response.length()), 0) == SOCKET_ERROR) {
            std::lock_guard lock(cout_mutex);
            std::cerr << "Error sending response: " << WSAGetLastError() << std::endl;
            break;
        }
    }

    closesocket(client_socket);
}

int main() {
    WSADATA wsaData;
    auto server_fd = INVALID_SOCKET;
    sockaddr_in address{};
    std::vector<std::thread> client_threads;

    // Initialize Winsock
    if (WSAStartup(MAKEWORD(2, 2), &wsaData) != 0) {
        std::cerr << "WSAStartup failed: " << WSAGetLastError() << std::endl;
        return -1;
    }

    // Creating socket file descriptor
    if ((server_fd = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP)) == INVALID_SOCKET) {
        std::cerr << "Socket creation failed: " << WSAGetLastError() << std::endl;
        WSACleanup();
        return -1;
    }

    // Set socket options to reuse address and port
    BOOL opt = TRUE;
    if (setsockopt(server_fd, SOL_SOCKET, SO_REUSEADDR, reinterpret_cast<char *>(&opt), sizeof(opt)) == SOCKET_ERROR) {
        std::cerr << "setsockopt failed: " << WSAGetLastError() << std::endl;
        closesocket(server_fd);
        WSACleanup();
        return -1;
    }

    // Initialize address structure
    memset(&address, 0, sizeof(address));
    address.sin_family = AF_INET;
    address.sin_addr.s_addr = INADDR_ANY;  // Accept connections from any IP
    address.sin_port = htons(PORT);        // Convert to network byte order

    // Bind socket to address and port
    if (bind(server_fd, reinterpret_cast<sockaddr *>(&address), sizeof(address)) == SOCKET_ERROR) {
        std::cerr << "Bind failed: " << WSAGetLastError() << std::endl;
        closesocket(server_fd);
        WSACleanup();
        return -1;
    }

    // Listen for connections
    if (listen(server_fd, 5) == SOCKET_ERROR) {  // Maximum 5 pending connections
        std::cerr << "Listen failed: " << WSAGetLastError() << std::endl;
        closesocket(server_fd);
        WSACleanup();
        return -1;
    }

    std::cout << "TCP Server listening on port " << PORT << "..." << std::endl;

    while (true) {
        sockaddr_in client_addr{};
        int client_addr_len = sizeof(client_addr);

        // Accept connection
        SOCKET client_socket = accept(server_fd, reinterpret_cast<struct sockaddr *>(&client_addr), &client_addr_len);
        if (client_socket == INVALID_SOCKET) {
            std::cerr << "Accept failed: " << WSAGetLastError() << std::endl;
            continue;
        }

        // Create thread to handle client
        client_threads.emplace_back(handle_client, client_socket, client_addr);
        client_threads.back().detach();  // Detach thread to run independently
    }

    // Close server socket
    closesocket(server_fd);
    WSACleanup();
    
    return 0;
}