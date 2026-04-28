#include <iostream>
#include <string>
#include <unordered_map>
#include <vector>
#include <cctype>

using namespace std;

int main()
{
    // Read entire source code from stdin
    string source, line;
    while (getline(cin, line))
        source += line + '\n';

    // Keyword mapping
    unordered_map<string, string> keywords = 
    {
        {"int", "INTSYM"},
        {"double", "DOUBLESYM"},
        {"scanf", "SCANFSYM"},
        {"printf", "PRINTFSYM"},
        {"if", "IFSYM"},
        {"then", "THENSYM"},
        {"while", "WHILESYM"},
        {"do", "DOSYM"}
    };

    vector<pair<string, string>> tokens; // store (lexeme, type)

    size_t n = source.size();
    size_t i = 0;

    auto is_ident_char = [](char c) {
        return isalnum(c);
    };

    while (i < n)
    {
        // Skip whitespace and comments
        while (i < n)
        {
            if (isspace(source[i]))
            {
                ++i;
            }
            else if (source[i] == '/' && i + 1 < n && source[i + 1] == '/')
            {
                // Single-line comment
                i += 2;
                while (i < n && source[i] != '\n')
                    ++i;
            }
            else if (source[i] == '/' && i + 1 < n && source[i + 1] == '*')
            {
                // Multi-line comment
                i += 2;
                bool closed = false;
                while (i + 1 < n)
                {
                    if (source[i] == '*' && source[i + 1] == '/')
                    {
                        i += 2;
                        closed = true;
                        break;
                    }
                    ++i;
                }
                if (!closed) // comment never closed, skip to end
                    i = n;
            }
            else
            {
                break;
            }
        }
        if (i >= n)
            break;

        char c = source[i];

        // Identifier or keyword
        if (isalpha(c))
        {
            size_t start = i++;
            while (i < n && is_ident_char(source[i]))
                ++i;
            string lexeme = source.substr(start, i - start);
            if (keywords.count(lexeme))
                tokens.emplace_back(lexeme, keywords[lexeme]);
            else
                tokens.emplace_back(lexeme, "IDENT");
            continue;
        }

        // Number (integer or floating point)
        if (isdigit(c) || (c == '.' && i + 1 < n && isdigit(source[i + 1])))
        {
            size_t start = i;
            bool has_dot = false;
            if (source[i] == '.')
            {
                has_dot = true;
                ++i;
            }
            // Read digits and at most one decimal point
            while (i < n)
            {
                if (isdigit(source[i]))
                {
                    ++i;
                }
                else if (source[i] == '.')
                {
                    if (has_dot)
                    {
                        // Second decimal point encountered
                        ++i; // consume it for error reporting
                        break;
                    }
                    has_dot = true;
                    ++i;
                }
                else
                {
                    break;
                }
            }

            string lexeme = source.substr(start, i - start);

            // Error checking with priority: 1 > 2 > 3
            int dot_count = 0;
            for (char ch : lexeme)
                if (ch == '.')
                    ++dot_count;
            
            // Priority 1: more than one decimal point
            if (dot_count > 1)
            {
                cout << "Malformed number: More than one decimal point in a floating point number.\n";
                return 0;
            }

            // Priority 2: decimal point at beginning or end
            if (lexeme.front() == '.' || lexeme.back() == '.')
            {
                cout << "Malformed number: Decimal point at the beginning or end of a floating point number.\n";
                return 0;
            }

            // Priority 3: leading zeros in integer part
            size_t dot_pos = lexeme.find('.');
            string int_part = (dot_pos == string::npos) ? lexeme : lexeme.substr(0, dot_pos);
            if (int_part.size() > 1 && int_part[0] == '0')
            {
                cout << "Malformed number: Leading zeros in an integer.\n";
                return 0;
            }

            tokens.emplace_back(lexeme, has_dot ? "DOUBLE" : "INT");
            continue;
        }

        // Two-character operators
        if (i + 1 < n)
        {
            string two = source.substr(i, 2);
            if (two == "==" || two == ">=" || two == "<=" || two == "!=")
            {
                tokens.emplace_back(two, "RO");
                i += 2;
                continue;
            }
            if (two == "&&" || two == "||")
            {
                tokens.emplace_back(two, "LO");
                i += 2;
                continue;
            }
        }

        // Single-character operators and delimiters
        switch (c)
        {
        case '=': tokens.emplace_back("=", "AO"); break;
        case '>': tokens.emplace_back(">", "RO"); break;
        case '<': tokens.emplace_back("<", "RO"); break;
        case '!': tokens.emplace_back("!", "LO"); break;
        case '+': tokens.emplace_back("+", "PLUS"); break;
        case '-': tokens.emplace_back("-", "MINUS"); break;
        case '*': tokens.emplace_back("*", "TIMES"); break;
        case '/': tokens.emplace_back("/", "DIVISION"); break;
        case ',': tokens.emplace_back(",", "COMMA"); break;
        case '(': tokens.emplace_back("(", "BRACE"); break;
        case ')': tokens.emplace_back(")", "BRACE"); break;
        case '{': tokens.emplace_back("{", "BRACE"); break;
        case '}': tokens.emplace_back("}", "BRACE"); break;
        case ';': tokens.emplace_back(";", "SEMICOLON"); break;

        // Unrecognizable characters (single &, |, or any other character)
        case '&':
        case '|':
        default:
            cout << "Unrecognizable characters.\n";
            return 0;
        }
        ++i;
    }

    // No lexical errors, output tokens
    for (const auto& token : tokens)
        cout << token.first << " " << token.second << "\n";
    
    return 0;
}

/*
=============== Comprehensive Test Cases ===============

Normal test case:
Input:
"int a, b;
double c=1.2; // single-line comment
scanf(a);
if (x > 0) then y = 1;
while (i < 10) do i = i + 1;
printf(c);"

Expected output:
int INTSYM
a IDENT
, COMMA
b IDENT
; SEMICOLON
double DOUBLESYM
c IDENT
= AO
1.2 DOUBLE
; SEMICOLON
scanf SCANFSYM
( BRACE
a IDENT
) BRACE
; SEMICOLON
if IFSYM
( BRACE
x IDENT
> RO
0 INT
) BRACE
then THENSYM
y IDENT
= AO
1 INT
; SEMICOLON
while WHILESYM
( BRACE
i IDENT
< RO
10 INT
) BRACE
do DOSYM
i IDENT
= AO
i IDENT
+ PLUS
1 INT
; SEMICOLON
printf PRINTFSYM
( BRACE
c IDENT
) BRACE
; SEMICOLON

Error test cases:
1. Multiple decimal points: "1.2.3" -> Malformed number: More than one decimal point in a floating point number.
2. Decimal point at wrong position: ".5" or "123." -> Malformed number: Decimal point at the beginning or end of a floating point number.
3. Leading zeros: "00123" -> Malformed number: Leading zeros in an integer.
4. Unrecognizable characters: "&" or "|" alone -> Unrecognizable characters.
*/
