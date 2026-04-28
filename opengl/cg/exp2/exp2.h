#ifndef CG_EXP2_H
#define CG_EXP2_H
#include <bits/stdc++.h>
using namespace std;

struct TableNode {
    double p;double delta_x;int y_max;
    TableNode *next;
    TableNode(const double p_, const double delta_x_, const int y_max_) : next(nullptr) {
        p = p_;delta_x = delta_x_;y_max = y_max_;
    }
};
class Table {
public:
    explicit Table(): head(nullptr) {size=0;}

    Table(const Table& other) : head(nullptr), size(0) {
        if (other.head == nullptr) return;
        const TableNode* otherCurr = other.head;
        TableNode* prev = nullptr;
        while (otherCurr != nullptr) {
            const auto newNode = new TableNode(otherCurr->p, otherCurr->delta_x, otherCurr->y_max);
            if (prev == nullptr) {
                head = newNode;
            } else {
                prev->next = newNode;
            }
            prev = newNode;
            otherCurr = otherCurr->next;
            size++;
        }
    }
    ~Table() {
        while (head != nullptr) {
            const TableNode* temp = head;
            head = head->next;
            delete temp;
        }
    }
    void insert_head(const double p_, const double delta_x_, const int y_max_) {
        const auto newNode = new TableNode(p_, delta_x_, y_max_);
        newNode->next = head;
        head = newNode;
        size++;
    }
    void remove(const int n) {
        if (n <= 0 || head == nullptr) return;
        // 删除第一个节点
        if (n == 1) {
            const TableNode* temp = head;
            head = head->next;
            delete temp;
            size--;
            return;
        }
        // 找到第n-1个节点
        TableNode* curr = head;
        for (int i = 1; i < n - 1 && curr->next != nullptr; i++) {
            curr = curr->next;
        }
        // 如果第n个节点存在，删除它
        if (curr->next != nullptr) {
            const TableNode* temp = curr->next;
            curr->next = curr->next->next;
            delete temp;
            size--;
        }
    }
    void insert_tail(const double p_, const double delta_x_, const int y_max_) {
        const auto newNode = new TableNode(p_, delta_x_, y_max_);
        if (head == nullptr) {
            head = newNode;
        } else {
            TableNode* curr = head;
            while (curr->next != nullptr) {
                curr = curr->next;
            }
            curr->next = newNode;
        }
        size++;
    }
    void sort() const {
        if (head == nullptr || head->next == nullptr) return;
        bool swapped;
        do {
            swapped = false;
            TableNode* curr = head;
            while (curr->next != nullptr) {
                if (curr->p > curr->next->p ||
                    (curr->p == curr->next->p && curr->delta_x > curr->next->delta_x)) {
                    // 交换节点数据
                    swap(curr->p, curr->next->p);
                    swap(curr->delta_x, curr->next->delta_x);
                    swap(curr->y_max, curr->next->y_max);
                    swapped = true;
                }
                curr = curr->next;
            }
        } while (swapped);
    }
    void display() const {
        const TableNode* curr = head;
        while (curr != nullptr) {
            cout << "(" << curr->p << "," << curr->delta_x << "," << curr->y_max << ")";
            if (curr->next != nullptr) {
                cout << " -> ";
            }
            curr = curr->next;
        }
        cout << endl;
    }
    void merge_sorted(const Table& other) {
        if (other.head == nullptr) return;

        const TableNode* otherCurr = other.head;
        while (otherCurr != nullptr) {
            insert_sorted(otherCurr->p, otherCurr->delta_x, otherCurr->y_max);
            otherCurr = otherCurr->next;
        }
    }

    void insert_sorted(const double p_, const double delta_x_, const int y_max_) {
        const auto newNode = new TableNode(p_, delta_x_, y_max_);

        if (head == nullptr || head->p > p_ || (head->p == p_ && head->delta_x > delta_x_)) {
            newNode->next = head;
            head = newNode;
        } else {
            TableNode* curr = head;
            while (curr->next != nullptr &&
                   (curr->next->p < p_ || (curr->next->p == p_ && curr->next->delta_x <= delta_x_))) {
                curr = curr->next;
            }
            newNode->next = curr->next;
            curr->next = newNode;
        }
        size++;
    }

    void removeYMax(const int y) {
        while (head != nullptr && head->y_max == y) {
            const TableNode* temp = head;
            head = head->next;
            delete temp;
            size--;
        }

        TableNode* curr = head;
        while (curr != nullptr && curr->next != nullptr) {
            if (curr->next->y_max == y) {
                const TableNode* temp = curr->next;
                curr->next = curr->next->next;
                delete temp;
                size--;
            } else {
                curr = curr->next;
            }
        }
    }
    void updateX() const {
        TableNode* curr = head;
        while (curr != nullptr) {
            curr->p += curr->delta_x;
            curr = curr->next;
        }
    }

    [[nodiscard]] TableNode* get_head() const { return head; }

private:
    TableNode* head;
    int size;
};

#endif //CG_EXP2_H