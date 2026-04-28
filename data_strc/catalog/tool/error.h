#ifndef ERROR_H
#define ERROR_H
#include<bits/stdc++.h>
#include <utility>

class illegalParameterValue final : public std::exception {
public:
    explicit illegalParameterValue(std::string  msg) : message(std::move(msg)) {}
    //返回string类型错误信息
    [[nodiscard]] const char* what() const noexcept override {
        return message.c_str();
    }
private:
    std::string message;//错误信息
};

#endif
