#include <bits/stdc++.h>
#define ll long long int
using namespace std;
static unsigned int p = 1;
int myrand(void) {
    p = p * 1103515245 + 12345;
    return ((unsigned int)(p / 65536) % 100);
}

struct Task {
    string name;
    ll duration;
    ll arrival_time;
    ll start_time;
    ll end_time;
    int task_id;
    explicit Task(string n = "", ll d = 0, ll a = 0, int id = 0)
        : name(std::move(n)), duration(d), arrival_time(a), start_time(-1), end_time(-1), task_id(id) {}
};

struct Event {
    ll time;
    int type;  // 0: 任务到达, 1: 任务完成
    Task task;
    int workshop_idx;
    bool operator<(const Event& other) const {
        if (time != other.time) return time > other.time;
        if (type != other.type) return type < other.type;  // 完成事件优先
        return task.task_id > other.task.task_id;
    }
};

struct Workshop {
    string name;
    string policy;
    bool busy;
    Task current_task;
    priority_queue<Task, vector<Task>, function<bool(const Task&, const Task&)>> waiting_tasks;
    explicit Workshop(string p = "") : policy(std::move(p)), busy(false), waiting_tasks(getComparator(policy)) {}

    static function<bool(const Task&, const Task&)> getComparator(const string& policy) {
        if (policy == "TF") {
            return [](const Task& a, const Task& b) {
                return a.arrival_time > b.arrival_time || (a.arrival_time == b.arrival_time && a.task_id > b.task_id);
            };
        }
        if (policy == "SF") {
            return [](const Task& a, const Task& b) {
                // 执行时间短的优先，相同执行时间字典序大的优先
                return a.duration > b.duration || (a.duration == b.duration && a.name < b.name);
            };
        }
        if (policy == "LF") {
            return [](const Task& a, const Task& b) {
                // 执行时间长的优先，相同执行时间字典序大的优先
                return a.duration < b.duration || (a.duration == b.duration && a.name < b.name);
            };
        }
        return {};
    }

    Task select_next_task() {
        if (waiting_tasks.empty()) return Task();
        Task selected = waiting_tasks.top();
        waiting_tasks.pop();
        return selected;
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    cin >> n >> m;
    vector<Workshop> workshops;
    map<string, int> workshop_map;
    for (int i = 0; i < n; i++) {
        string name, policy;
        cin >> name >> policy;
        workshops.emplace_back(policy);
        workshops.back().name = name;
        workshop_map[name] = i;
    }
    priority_queue<Event> events;
    vector<pair<ll, int>> results;
    vector<Task> all_tasks;
    for (int i = 0; i < m; i++) {
        int  d, k;ll t;
        string s;
        cin >> t >> s >> d >> k;
        vector<string> chosen_workshops(k);
        for (int j = 0; j < k; j++) {
            cin >> chosen_workshops[j];
        }
        Task new_task(s, d, t, i);
        all_tasks.push_back(new_task);
        int p_value = 100 / k;
        int assigned_workshop = -1;
        for (int j = 0; j < k - 1; j++) {

            int r = myrand();
            if (p_value > r) {
                assigned_workshop = workshop_map[chosen_workshops[j]];
                break;
            }
        }
        if (assigned_workshop == -1) {
            assigned_workshop = workshop_map[chosen_workshops[k - 1]];
        }
        events.push({t, 0, new_task, assigned_workshop});
    }

    while (!events.empty()) {
        Event event = events.top();
        events.pop();
        Workshop& workshop = workshops[event.workshop_idx];
        if (event.type == 0) {  // 任务到达
            Task task = event.task;
            if (!workshop.busy) {
                workshop.busy = true;
                task.start_time = event.time;
                task.end_time = event.time + task.duration;
                events.push({task.end_time, 1, task, event.workshop_idx});
            } else {
                workshop.waiting_tasks.push(task);
            }
        } else {  // 任务完成
            results.emplace_back(event.time, event.task.task_id);
            workshop.busy = false;
            if (!workshop.waiting_tasks.empty()) {
                Task next_task = workshop.select_next_task();
                next_task.start_time = event.time;
                next_task.end_time = event.time + next_task.duration;
                workshop.busy = true;
                events.push({next_task.end_time, 1, next_task, event.workshop_idx});
            }
        }
    }

    stable_sort(results.begin(), results.end(), [](const auto& a, const auto& b) {
        return a.first < b.first || (a.first == b.first && a.second < b.second);
    });

    for (const auto&[fst, snd] : results) {
        ll time = fst;
        int task_id = snd;
        cout << time << " " << all_tasks[task_id].name << "\n";
    }
    return 0;
}