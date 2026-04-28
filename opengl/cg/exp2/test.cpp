
#include <iostream>
using namespace std;

// 链表节点结构体
struct ListNode {
    int data;
    ListNode* next;
    
    ListNode(int val) : data(val), next(nullptr) {}
};

// 链表类
class LinkedList {
private:
    ListNode* head;
    
public:
    // 构造函数
    LinkedList() : head(nullptr) {}
    
    // 析构函数
    ~LinkedList() {
        clear();
    }
    
    // 在链表头部插入节点
    void insertAtHead(int val) {
        ListNode* newNode = new ListNode(val);
        newNode->next = head;
        head = newNode;
    }
    
    // 在链表尾部插入节点
    void insertAtTail(int val) {
        ListNode* newNode = new ListNode(val);
        if (head == nullptr) {
            head = newNode;
            return;
        }
        
        ListNode* curr = head;
        while (curr->next != nullptr) {
            curr = curr->next;
        }
        curr->next = newNode;
    }
    
    // 删除指定值的节点
    void deleteNode(int val) {
        if (head == nullptr) return;
        
        if (head->data == val) {
            ListNode* temp = head;
            head = head->next;
            delete temp;
            return;
        }
        
        ListNode* curr = head;
        while (curr->next != nullptr && curr->next->data != val) {
            curr = curr->next;
        }
        
        if (curr->next != nullptr) {
            ListNode* temp = curr->next;
            curr->next = curr->next->next;
            delete temp;
        }
    }
    
    // 显示链表
    void display() {
        ListNode* curr = head;
        while (curr != nullptr) {
            cout << curr->data;
            if (curr->next != nullptr) {
                cout << " -> ";
            }
            curr = curr->next;
        }
        cout << endl;
    }
    
    // 获取链表长度
    int size() {
        int count = 0;
        ListNode* curr = head;
        while (curr != nullptr) {
            count++;
            curr = curr->next;
        }
        return count;
    }
    
    // 冒泡排序
    void bubbleSort() {
        if (head == nullptr || head->next == nullptr) {
            return; // 空链表或只有一个节点，无需排序
        }
        
        bool swapped;
        do {
            swapped = false;
            ListNode* curr = head;
            
            while (curr->next != nullptr) {
                if (curr->data > curr->next->data) {
                    // 交换数据
                    int temp = curr->data;
                    curr->data = curr->next->data;
                    curr->next->data = temp;
                    swapped = true;
                }
                curr = curr->next;
            }
        } while (swapped);
    }
    
    // 清空链表
    void clear() {
        while (head != nullptr) {
            ListNode* temp = head;
            head = head->next;
            delete temp;
        }
    }
    
    // 检查链表是否为空
    bool isEmpty() {
        return head == nullptr;
    }
};

int main() {
    LinkedList list;
    
    cout << "=== 链表测试程序 ===" << endl;
    
    // 测试插入操作
    cout << "\n1. 测试插入操作:" << endl;
    list.insertAtTail(64);
    list.insertAtTail(34);
    list.insertAtTail(25);
    list.insertAtTail(12);
    list.insertAtTail(22);
    list.insertAtTail(11);
    list.insertAtTail(90);
    
    cout << "插入数据后的链表: ";
    list.display();
    cout << "链表长度: " << list.size() << endl;
    
    // 测试冒泡排序
    cout << "\n2. 测试冒泡排序:" << endl;
    cout << "排序前: ";
    list.display();
    
    list.bubbleSort();
    
    cout << "排序后: ";
    list.display();
    
    // 测试删除操作
    cout << "\n3. 测试删除操作:" << endl;
    cout << "删除节点25前: ";
    list.display();
    
    list.deleteNode(25);
    
    cout << "删除节点25后: ";
    list.display();
    cout << "链表长度: " << list.size() << endl;
    
    // 测试头部插入
    cout << "\n4. 测试头部插入:" << endl;
    list.insertAtHead(5);
    cout << "在头部插入5后: ";
    list.display();
    
    // 再次排序
    cout << "\n5. 再次排序:" << endl;
    list.bubbleSort();
    cout << "排序后: ";
    list.display();
    
    return 0;
}