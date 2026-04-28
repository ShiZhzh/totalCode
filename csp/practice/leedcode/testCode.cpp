#include<bits/stdc++.h>
using namespace std;
struct TreeNode {
    int val;
    TreeNode *left;
    TreeNode *right;
    TreeNode() : val(0), left(nullptr), right(nullptr) {}
    TreeNode(int x) : val(x), left(nullptr), right(nullptr) {}
    TreeNode(int x, TreeNode *left, TreeNode *right) : val(x), left(left), right(right) {}
};
class Solution {
public:
    bool canFinish(int numCourses, vector<vector<int>>& prerequisites) {
        if(numCourses<=1)return true;
        vector<vector<int>>G(numCourses);
        vector<bool>inDegree(numCourses,false);
        for(auto&i:prerequisites){
            if (i[0]==i[1])return false;
            G[i[1]].push_back(i[0]);
            inDegree[i[0]]=true;
        }
        vector<int> zeroNode;
        for(int i=0;i<numCourses;i++){
            if(!inDegree[i])zeroNode.push_back(i);
        }
        if(!zeroNode.size())return false;
        vector<bool>visit(numCourses,false);
        for(auto&i:zeroNode){
            if(!visit[i])dfs(i,G,visit);
        }
        for(bool i:visit)if(!i)return false;
        return true;
    }
    void dfs(int start,vector<vector<int>>&G,vector<bool>&visit){
        visit[start]=true;
        for(auto&i:G[start]){
            dfs(i,G,visit);
        }
    }
};
int main() {
    Solution s;
    vector<vector<int>> v={{1,0},{1,2},{0,1}};
    cout<<s.canFinish(3,v);
    return 0;
}
/*

 */