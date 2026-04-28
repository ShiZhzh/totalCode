#if 0
#include<cstdio>
#include<stdio.h>
#include<stdlib.h>
#include<graphics.h>
// #include<conio.h>
#include<math.h>
#define SIZE 17
int num = 1;//1 is white piece
int num_ = -1;
int board[SIZE][SIZE] = { 0 };
int score[SIZE][SIZE] = { 0 };
int a =0;
int b = 0;
int x = 0;
int y = 0;
int point = 0;
char whitescore = '0';
char blackscore = '0';

void file_it() {
	FILE*p;
	p = fopen("../fiveclass\\rem.txt", "a");
	fprintf(p, "%d %d\n",  x, y);
	fclose(p);
}

void init_a() {
	IMAGE img_a;
	IMAGE img_b;
	IMAGE img_c;
	IMAGE img_d;
	IMAGE img_e;
	loadimage(&img_a, "../fiveclass\\fiveclasspicture\\bk1.jpg");
	loadimage(&img_b, "../fiveclass\\fiveclasspicture\\pvp.png");
	loadimage(&img_c, "../fiveclass\\fiveclasspicture\\pve.png");
	loadimage(&img_d, "../fiveclass\\fiveclasspicture\\huifang.png");
	loadimage(&img_e, "../fiveclass\\fiveclasspicture\\exit.png");
	putimage(0, 0, &img_a);
	putimage(400, 150, &img_b);
	putimage(400, 300, &img_c);
	putimage(400, 450, &img_d);
	putimage(800, 0, &img_e);
}//调用图片

void init_board() {
	IMAGE img_bg;
	loadimage(&img_bg, "../fiveclass\\fiveclasspicture\\bk.jpg");
	putimage(0, 0, &img_bg);
}//调用图片

void init_choose() {
	IMAGE img_choose;
	loadimage(&img_choose, "../fiveclass\\fiveclasspicture\\choose.png");
	putimage(0, 0, &img_choose);
}

void init_boardpve() {
	IMAGE img_bgpve;
	loadimage(&img_bgpve, "../fiveclass\\fiveclasspicture\\bkpve.png");
	putimage(0, 0, &img_bgpve);
}//调用图片

void draw_bk() {
	setlinecolor(BLACK);
	for (int x = 50; x < 900; x += 50) {
		line(x, 50, x, 850);
	}
	for (int y = 50; y< 900; y += 50) {
		line(50,y, 850 ,y );
	}
	setfillcolor(BLACK);
	fillcircle(3*50+50,3*50+50,3);
	fillcircle(13 * 50 + 50, 3 * 50 + 50, 4);
	fillcircle(3 * 50 + 50, 13 * 50 + 50, 4);
	fillcircle(13 * 50 + 50, 13 * 50 + 50, 4);
	fillcircle(8 * 50 + 50, 8 * 50 + 50, 5);
}

void show_whiteturn() {
	IMAGE img_whiteturn;
	loadimage(&img_whiteturn, "../fiveclass\\fiveclasspicture\\whiteturn.png");
	putimage(700, 900, &img_whiteturn);
}

void show_blackturn() {
	IMAGE img_blackturn;
	loadimage(&img_blackturn, "../fiveclass\\fiveclasspicture\\blackturn.png");
	putimage(700, 900, &img_blackturn);
}

int getposition(int x) {
	int a;
	a = (x + 25) / 50 - 1;
	return a;
}//这个函数使鼠标坐标标准化

int returnposition(int a) {
	int x;
	x = 50 * (a + 1) - 25;
	return x;
}

void draw_piece(int x,int y) {
	a = getposition(x);
	b = getposition(y);
	point = 0;
	if (num == 1) {
		setfillcolor(WHITE);
	}
	else {
		setfillcolor(BLACK);
	}
	int m, n;
	m = (x+25) / 50-1 ;
	n = (y+25) / 50-1 ;
	if (board[m][n] != 0) {
		point++;
		return ;
	}

	fillcircle((m+1)*50,(n+1)*50,24);
	if (num == -1){
		show_whiteturn();
	}
	else {
		show_blackturn();
	}
	file_it();//wenjian
	board[m][n] = num;
	num = num*(-1);
}

int check(int x, int y) {
	if (x < 2 || y < 2 || x>15 || y>15)
		return 0;

	if (board[x][y] == board[x - 1][y] && board[x][y] == board[x - 2][y] && board[x][y] == board[x + 1][y] && board[x][y] == board[x + 2][y]) {
		return 1;
	}
	if (board[x][y] == board[x][y - 1] && board[x][y] == board[x][y - 2] && board[x][y] == board[x][y + 1] && board[x][y] == board[x][y + 2]) {
		return 1;
	}
	if (board[x][y] == board[x - 1][y - 1] && board[x][y] == board[x - 2][y - 2] && board[x][y] == board[x + 1][y + 1] && board[x][y] == board[x + 2][y + 2]) {
		return 1;
	}
	if (board[x][y] == board[x - 1][y + 1] && board[x][y] == board[x - 2][y + 2] && board[x][y] == board[x + 1][y - 1] && board[x][y] == board[x + 2][y - 2]) {
		return 1;
	}
	return 0;

}

int check_over() {
	for (int i = 0; i < SIZE; i++) {
		for (int j = 0; j < SIZE; j++) {
			if (board[i][j] == 0) {
				continue;
			}
			if (check(i, j) == 1) {
				return 1;
			}
		}
	}
return 0;
}

void show_white_win() {
	IMAGE img_white;
	IMAGE img_continue;
	loadimage(&img_white, "../fiveclass\\fiveclasspicture\\whitewin.png");
	loadimage(&img_continue, "../fiveclass\\fiveclasspicture\\continue.png");
	putimage(250, 0, &img_white);
	putimage(700, 900, &img_continue);
}

void show_black_win() {
	IMAGE img_black;
	IMAGE img_continue;
	loadimage(&img_black, "../fiveclass\\fiveclasspicture\\blackwin.png");
	loadimage(&img_continue, "../fiveclass\\fiveclasspicture\\continue.png");
	putimage(250, 0, &img_black);
	putimage(700, 900, &img_continue);
}

void showscore() {
	setbkcolor(WHITE);
	settextcolor(BLACK);
	outtextxy(50, 950, whitescore);
	char c = ':';
	outtextxy(70, 950, c);
	outtextxy(90, 950, blackscore);
}

//直线检查
int score1(int i,int j) {
	int score = 0;
	if (board[i - 1][j] == board[i - 2][j] && board[i - 2][j] == board[i - 3][j] && board[i - 3][j] == num && board[i - 4][j] == 0) {
		score += 90;
	}
	if (board[i - 1][j] == board[i - 2][j] && board[i - 2][j] == board[i - 3][j] && board[i - 3][j] == board[i - 4][j] && board[i - 4][j] == num) {
		score += 220;
	}
	if (board[i - 1][j] == board[i - 2][j] && board[i - 2][j] == board[i - 3][j] && board[i - 3][j] == num_ && board[i - 4][j] == 0) {
		score += 90;
	}
	if (board[i - 1][j] == board[i - 2][j] && board[i - 2][j] == board[i - 3][j] && board[i - 3][j] == board[i - 4][j] && board[i - 4][j] == num_) {
		score += 210;
	}
	if (board[i - 1][j] == board[i - 2][j] && board[i - 2][j] == board[i +1][j] && board[i - 1][j] == num&&board[i-3][j]==0) {
		score += 150;
	}
	if (board[i - 1][j] == board[i - 2][j] && board[i - 2][j] == board[i +1][j]&&board[i-1][j]==num_&&board[i - 3][j] == 0) {
		score += 170;
	}
	if (board[i - 1][j] == board[i - 2][j] && board[i - 3][j] == 0 &&board[i-1][j]==num&& board[i + 1][j] == 0) {
		score += 50;
	}
	return score;
}
//left

int score2(int i, int j) {
	int score = 0;
	if (board[i + 1][j] == board[i + 2][j] && board[i + 2][j] == board[i + 3][j] && board[i + 3][j] == num && board[i + 4][j] == 0) {
		score += 90;
	}
	if (board[i + 1][j] == board[i + 2][j] && board[i + 2][j] == board[i + 3][j] && board[i + 3][j] == board[i + 4][j] && board[i + 4][j] == num) {
		score += 220;
	}
	if (board[i + 1][j] == board[i + 2][j] && board[i + 2][j] == board[i + 3][j] && board[i + 3][j] == num_ && board[i + 4][j] == 0) {
		score += 90;
	}
	if (board[i + 1][j] == board[i + 2][j] && board[i + 2][j] == board[i + 3][j] && board[i + 3][j] == board[i + 4][j] && board[i + 4][j] == num_) {
		score += 210;
	}
	if (board[i + 1][j] == board[i + 2][j] && board[i + 2][j] == board[i-1][j]&& board[i + 1][j] == num && board[i + 3][j] == 0) {
		score += 150;
	}
	if (board[i + 1][j] == board[i + 2][j] && board[i + 2][j] == board[i -1][j]&& board[i + 1][j] == num_ && board[i + 3][j] == 0) {
		score += 170;
	}
	if (board[i + 1][j] == board[i + 2][j] && board[i + 3][j] == 0 &&board[i+1][j]==num&& board[i - 1][j] == 0) {
		score += 50;
	}
	return score;
}
//right

int score3(int i, int j) {
	int score = 0;
	if (board[i][j - 1] == board[i][j - 2] && board[i][j - 2] == board[i][j - 3] && board[i][j - 3] == num && board[i][j - 4] == 0) {
		score += 90;
	}
	if (board[i][j - 1] == board[i][j - 2] && board[i][j - 2] == board[i][j - 3] && board[i][j - 3] == board[i][j - 4] && board[i][j - 4] == num) {
		score += 220;
	}
	if (board[i][j - 1] == board[i][j - 2] && board[i][j - 2] == board[i][j - 3] && board[i][j - 3] == num_ && board[i][j - 4] == 0) {
		score += 90;
	}
	if (board[i][j - 1] == board[i][j - 2] && board[i][j - 2] == board[i][j - 3] && board[i][j - 3] == board[i][j - 4] && board[i][j - 4] == num_) {
		score += 210;
	}
	if (board[i][j- 1] == board[i][j - 2] && board[i][j - 2] == board[i][j +1]  && board[i][j - 1] == num && board[i ][j- 3] == 0) {
		score += 150;
	}
	if (board[i][j - 1] == board[i][j - 2] && board[i][j - 2] == board[i][j +1] && board[i][j - 1] == num_ && board[i][j - 3] == 0) {
		score += 170;
	}
	if (board[i][j - 1] == board[i][j - 2] && board[i][j - 3] == 0 && board[i][j - 1] == num&&board[i][j+1]==0) {
		score += 50;
	}
	return score;
}
//up

int score4(int i, int j) {
	int score = 0;
	if (board[i][j + 1] == board[i][j + 2] && board[i][j + 2] == board[i][j + 3] && board[i][j + 3] == num && board[i][j + 4] == 0) {
		score += 90;
	}
	if (board[i][j + 1] == board[i][j + 2] && board[i][j + 2] == board[i][j + 3] && board[i][j + 3] == board[i][j + 4] && board[i][j + 4] == num) {
		score += 220;
	}
	if (board[i][j + 1] == board[i][j + 2] && board[i][j + 2] == board[i][j + 3] && board[i][j + 3] == num_ && board[i][j + 4] == 0) {
		score += 90;
	}
	if (board[i][j + 1] == board[i][j + 2] && board[i][j + 2] == board[i][j + 3] && board[i][j + 3] == board[i][j + 4] && board[i][j + 4] == num_) {
		score += 210;
	}
	if (board[i ][j+ 1] == board[i ][j+ 2] && board[i ][j+ 2] == board[i][j -1] && board[i][j + 1] == num && board[i][j + 3] == 0) {
		score += 150;
	}
	if (board[i ][j+ 1] == board[i ][j+ 2] && board[i ][j+ 2] == board[i ][j-1] && board[i ][j+ 1] == num_ && board[i][j + 3] == 0) {
		score += 170;
	}
	if (board[i][j + 1] == board[i][j +2] && board[i][j + 3] == 0 && board[i][j + 1] == num && board[i][j - 1] == 0) {
		score += 50;
	}
	return score;
}
//down

int score5(int i, int j) {
	int score = 0;
	if (board[i - 1][j - 1] == board[i - 2][j - 2] && board[i - 2][j - 2] == board[i - 3][j - 3] && board[i - 3][j - 3] == num && board[i - 4][j - 4] == 0) {
		score += 90;
	}
	if (board[i - 1][j - 1] == board[i - 2][j - 2] && board[i - 2][j - 2] == board[i - 3][j - 3] && board[i - 3][j - 3] == board[i - 4][j - 4] && board[i - 4][j - 4] == num) {
		score += 220;
	}
	if (board[i - 1][j - 1] == board[i - 2][j - 2] && board[i - 2][j - 2] == board[i - 3][j - 3] && board[i - 3][j - 3] == num_ && board[i - 4][j - 4] == 0) {
		score += 90;
	}
	if (board[i - 1][j - 1] == board[i - 2][j - 2] && board[i - 2][j - 2] == board[i - 3][j - 3] && board[i - 3][j - 3] == board[i - 4][j - 4] && board[i - 4][j - 4] == num_) {
		score += 210;
	}
	if (board[i-1][j - 1] == board[i-2][j - 2] && board[i-2][j - 2] == board[i+1][j+1]&& board[i-1][j - 1] == num && board[i-3][j - 3] == 0) {
		score += 150;
	}
	if (board[i - 1][j - 1] == board[i - 2][j - 2] && board[i - 2][j - 2] == board[i +1][j +1]&& board[i - 1][j - 1] == num_ && board[i - 3][j - 3] == 0) {
		score += 170;
	}
	if (board[i-1][j - 1] == board[i-2][j - 2] && board[i-3][j - 3] == 0 && board[i-1][j - 1] == num && board[i+1][j + 1] == 0) {
		score += 50;
	}
	return score;
}
//left up

int score6(int i, int j) {
	int score = 0;
	if (board[i + 1][j - 1] == board[i + 2][j - 2] && board[i + 2][j - 2] == board[i + 3][j - 3] && board[i + 3][j - 3] == num && board[i + 3][j - 4] == 0) {
		score += 90;
	}
	if (board[i + 1][j - 1] == board[i + 2][j - 2] && board[i + 2][j - 2] == board[i + 3][j - 3] && board[i + 3][j - 3] == board[i + 4][j - 4] && board[i + 4][j - 4] == num) {
		score += 220;
	}
	if (board[i + 1][j - 1] == board[i + 2][j - 2] && board[i + 2][j - 2] == board[i + 3][j - 3] && board[i + 3][j - 3] == num_&& board[i + 3][j - 4] == 0) {
		score += 90;
	}
	if (board[i + 1][j - 1] == board[i + 2][j - 2] && board[i + 2][j - 2] == board[i + 3][j - 3] && board[i + 3][j - 3] == board[i + 4][j - 4] && board[i + 4][j - 4] == num_) {
		score += 210;
	}
	if (board[i + 1][j - 1] == board[i + 2][j - 2] && board[i + 2][j - 2] == board[i -1][j +1]&&board[i + 1][j - 1] == num && board[i + 3][j - 3] == 0) {
		score += 150;
	}
	if (board[i + 1][j - 1] == board[i + 2][j - 2] && board[i + 2][j - 2] == board[i -1][j +1]&&board[i + 1][j - 1] == num_ && board[i + 3][j - 3] == 0) {
		score += 170;
	}
	if (board[i + 1][j - 1] == board[i + 2][j - 2] && board[i + 3][j - 3] == 0 && board[i + 1][j - 1] == num && board[i - 1][j + 1] == 0) {
		score += 50;
	}
	return score;
}
//right up

int score7(int i, int j) {
	int score = 0;
	if (board[i - 1][j + 1] == board[i - 2][j + 2] && board[i - 2][j + 2] == board[i - 3][j + 3] && board[i - 3][j + 3] == num && board[i - 4][j + 4] == 0) {
		score += 90;
	}
	if (board[i - 1][j + 1] == board[i - 2][j + 2] && board[i - 2][j + 2] == board[i - 3][j + 3] && board[i - 3][j + 3] == board[i - 4][j + 4] && board[i - 4][j + 4] == num) {
		score += 220;
	}
	if (board[i - 1][j + 1] == board[i - 2][j + 2] && board[i - 2][j + 2] == board[i - 3][j + 3] && board[i - 3][j + 3] == num_ && board[i - 4][j + 4] == 0) {
		score += 90;
	}
	if (board[i - 1][j + 1] == board[i - 2][j + 2] && board[i - 2][j + 2] == board[i - 3][j + 3] && board[i - 3][j + 3] == board[i - 4][j + 4] && board[i - 4][j + 4] == num_) {
		score += 210;
	}
	if (board[i - 1][j + 1] == board[i - 2][j + 2] && board[i - 2][j + 2] == board[i +1][j -1] &&  board[i - 1][j + 1] == num && board[i - 3][j + 3] == 0) {
		score += 150;
	}
	if (board[i - 1][j + 1] == board[i - 2][j + 2] && board[i - 2][j + 2] == board[i +1][j -1] &&  board[i - 1][j + 1] == num_ && board[i - 3][j + 3] == 0) {
		score += 170;
	}
	if (board[i-1][j + 1] == board[i-2][j + 2] && board[i-3][j + 3] == 0 && board[i-1][j + 1] == num && board[i+1][j - 1] == 0) {
		score += 50;
	}
	return score;
}
//left down

int score8(int i, int j) {
	int score = 0;
	if (board[i + 1][j + 1] == board[i + 2][j + 2] && board[i + 2][j + 2] == board[i + 3][j + 3] && board[i + 3][j + 3] == num && board[i + 3][j + 4] == 0) {
		score += 90;
	}
	if (board[i + 1][j + 1] == board[i + 2][j + 2] && board[i + 2][j + 2] == board[i + 3][j + 3] && board[i + 3][j + 3] == board[i + 4][j + 4] && board[i + 4][j + 4] == num) {
		score += 220;
	}
	if (board[i + 1][j + 1] == board[i + 2][j + 2] && board[i + 2][j + 2] == board[i + 3][j + 3] && board[i + 3][j + 3] == num_ && board[i + 3][j + 4] == 0) {
		score += 90;
	}
	if (board[i + 1][j + 1] == board[i + 2][j + 2] && board[i + 2][j + 2] == board[i + 3][j + 3] && board[i + 3][j + 3] == board[i + 4][j + 4] && board[i + 4][j + 4] == num_) {
		score += 210;
	}
	if (board[i + 1][j + 1] == board[i + 2][j + 2] && board[i + 2][j + 2] == board[i -1][j -1] && board[i + 1][j + 1] == num && board[i + 3][j + 3] == 0) {
		score += 150;
	}
	if (board[i + 1][j + 1] == board[i + 2][j + 2] && board[i + 2][j + 2] == board[i -1][j -1] && board[i + 1][j + 1] == num_ && board[i + 3][j + 3] == 0) {
		score += 170;
	}
	if (board[i + 1][j + 1] == board[i + 2][j + 2] && board[i + 3][j + 3] == 0 && board[i + 1][j + 1] == num && board[i - 1][j - 1] == 0) {
		score += 50;
	}
	return score;
}
//right down

//禁手
int vscore1(int i, int j) {
	int score = 0;
	if (board[i][j - 1] == board[i][j - 2] && board[i][j - 3] == 0 && board[i][j + 1] == 0 && board[i + 1][j - 1] == board[i + 2][j - 2] && board[i + 3][j - 3] == 0 && board[i-1][j+1]==0&&board[i][j - 1] == board[i + 1][j - 1] && board[i][j - 1] == num) {
		score += 70;
	}
	if (board[i][j - 1] == board[i][j - 2] && board[i][j - 3] == 0 && board[i][j + 1] == 0 && board[i + 1][j - 1] == board[i + 2][j - 2] && board[i + 3][j - 3] == 0&&board[i - 1][j + 1] == 0 && board[i][j - 1] == board[i + 1][j - 1] && board[i][j - 1] == num_) {
		score += 70;
	}
	return score;
}

int vscore2(int i, int j) {
	int score = 0;
	if (board[i][j - 1] == board[i][j - 2] && board[i][j - 3] == 0 && board[i][j + 1] == 0 && board[i - 1][j - 1] == board[i - 2][j - 2] && board[i - 3][j - 3] == 0 && board[i + 1][j + 1] == 0 && board[i][j - 1] == board[i - 1][j - 1] && board[i][j - 1] == num) {
		score += 70;
	}
	if (board[i][j - 1] == board[i][j - 2] && board[i][j - 3] == 0 && board[i][j + 1] == 0 && board[i - 1][j - 1] == board[i - 2][j - 2] && board[i - 3][j - 3] == 0 && board[i + 1][j + 1] == 0 && board[i][j - 1] == board[i - 1][j - 1] && board[i][j - 1] == num_) {
		score += 70;
	}
	return score;
}

int vscore3(int i, int j) {
	int score = 0;
	if (board[i][j + 1] == board[i][j + 2] && board[i][j + 3] == 0 && board[i][j - 1] == 0 && board[i - 1][j + 1] == board[i - 2][j + 2] && board[i - 3][j + 3] == 0 && board[i + 1][j - 1] == 0 && board[i][j + 1] == board[i - 1][j + 1] && board[i][j + 1] == num) {
		score += 70;
	}
	if (board[i][j + 1] == board[i][j + 2] && board[i][j + 3] == 0 && board[i][j - 1] == 0 && board[i - 1][j + 1] == board[i - 2][j + 2] && board[i - 3][j + 3] == 0 && board[i + 1][j - 1] == 0 && board[i][j + 1] == board[i - 1][j + 1] && board[i][j + 1] == num_) {
		score += 70;
	}
	return score;
}

int vscore4(int i, int j) {
	int score = 0;
	if (board[i][j + 1] == board[i][j + 2] && board[i][j + 3] == 0 && board[i][j - 1] == 0 && board[i + 1][j + 1] == board[i + 2][j + 2] && board[i + 3][j + 3] == 0 && board[i - 1][j - 1] == 0 && board[i][j + 1] == board[i + 1][j + 1] && board[i][j + 1] == num) {
		score += 70;
	}
	if (board[i][j + 1] == board[i][j + 2] && board[i][j + 3] == 0 && board[i][j - 1] == 0 && board[i + 1][j + 1] == board[i + 2][j + 2] && board[i + 3][j + 3] == 0 && board[i - 1][j - 1] == 0 && board[i][j + 1] == board[i + 1][j + 1] && board[i][j + 1] == num_) {
		score += 70;
	}
	return score;
}

int vscore5(int i, int j) {
	int score = 0;
	if (board[i + 1][j] == board[i + 2][j] && board[i + 3][j] == 0 && board[i - 1][j] == 0 && board[i + 1][j - 1] == board[i + 2][j - 2] && board[i + 3][j - 3] == 0 && board[i - 1][j + 1] == 0 && board[i + 1][j] == board[i + 1][j - 1] && board[i + 1][j] == num) {
		score += 70;
	}
	if (board[i + 1][j] == board[i + 2][j] && board[i + 3][j] == 0 && board[i - 1][j] == 0 && board[i + 1][j - 1] == board[i + 2][j - 2] && board[i + 3][j - 3] == 0 && board[i - 1][j + 1] == 0 && board[i + 1][j] == board[i + 1][j - 1] && board[i + 1][j] == num_) {
		score += 70;
	}
	return score;
}

int vscore6(int i, int j) {
	int score = 0;
	if (board[i- 1][j ] == board[i - 2][j] && board[i - 3][j] == 0 && board[i+ 1][j ] == 0 && board[i - 1][j - 1] == board[i - 2][j - 2] && board[i - 3][j - 3] == 0 && board[i + 1][j + 1] == 0 && board[i- 1][j ] == board[i - 1][j - 1] && board[i- 1][j ] == num) {
		score += 70;
	}
	if (board[i- 1][j ] == board[i - 2][j] && board[i - 3][j] == 0 && board[i + 1][j] == 0 && board[i - 1][j - 1] == board[i - 2][j - 2] && board[i - 3][j - 3] == 0 && board[i + 1][j + 1] == 0 && board[i - 1][j] == board[i - 1][j - 1] && board[i - 1][j] == num_) {
		score += 70;
	}
	return score;
}

int vscore7(int i, int j) {
	int score = 0;
	if (board[i - 1][j] == board[i - 2][j] && board[i - 3][j] == 0 && board[i + 1][j] == 0 && board[i - 1][j + 1] == board[i - 2][j + 2] && board[i - 3][j + 3] == 0 && board[i + 1][j - 1] == 0 && board[i - 1][j] == board[i - 1][j + 1] && board[i - 1][j] == num) {
		score += 70;
	}
	if (board[i - 1][j] == board[i - 2][j] && board[i - 3][j] == 0 && board[i + 1][j] == 0 && board[i - 1][j + 1] == board[i - 2][j + 2] && board[i - 3][j + 3] == 0 && board[i + 1][j - 1] == 0 && board[i - 1][j] == board[i - 1][j + 1] && board[i - 1][j] == num_) {
		score += 70;
	}
	return score;
}

int vscore8(int i, int j) {
	int score = 0;
	if (board[i+ 1][j ] == board[i + 2][j] && board[i + 3][j] == 0 && board[i - 1][j] == 0 && board[i + 1][j + 1] == board[i + 2][j + 2] && board[i + 3][j + 3] == 0 && board[i - 1][j - 1] == 0 && board[i + 1][j] == board[i + 1][j + 1] && board[i + 1][j] == num) {
		score += 70;
	}
	if (board[i+ 1][j ] == board[i + 2][j] && board[i + 3][j] == 0 && board[i - 1][j] == 0 && board[i + 1][j + 1] == board[i + 2][j + 2] && board[i + 3][j + 3] == 0 && board[i - 1][j - 1] == 0 && board[i + 1][j] == board[i + 1][j + 1] && board[i + 1][j] == num_) {
		score += 70;
	}
	return score;
}

int lscore1(int i, int j) {
	int score = 0;
	if (board[i][j - 1] == board[i][j - 2] && board[i][j - 3] == 0 && board[i][j + 1] == 0 && board[i + 1][j] == board[i + 2][j] && board[i + 3][j] == 0 && board[i - 1][j] == 0 && board[i][j - 1] == board[i + 1][j] && board[i][j - 1] == num) {
		score += 70;
	}
	if (board[i][j - 1] == board[i][j - 2] && board[i][j - 3] == 0 && board[i][j + 1] == 0 && board[i + 1][j] == board[i + 2][j] && board[i + 3][j] == 0 && board[i - 1][j] == 0 && board[i][j - 1] == board[i + 1][j] && board[i][j - 1] == num_) {
		score += 70;
	}
	return score;
}

int lscore2(int i, int j) {
	int score = 0;
	if (board[i][j - 1] == board[i][j - 2] && board[i][j - 3] == 0 && board[i][j + 1] == 0 && board[i - 1][j] == board[i - 2][j] && board[i - 3][j] == 0 && board[i + 1][j] == 0 && board[i][j - 1] == board[i - 1][j] && board[i][j - 1] == num) {
		score += 70;
	}
	if (board[i][j - 1] == board[i][j - 2] && board[i][j - 3] == 0 && board[i][j + 1] == 0 && board[i - 1][j] == board[i - 2][j] && board[i - 3][j] == 0 && board[i + 1][j] == 0 && board[i][j - 1] == board[i - 1][j] && board[i][j - 1] == num_) {
		score += 70;
	}
	return score;
}

int lscore3(int i, int j) {
	int score = 0;
	if (board[i][j + 1] == board[i][j + 2] && board[i][j + 3] == 0 && board[i][j - 1] == 0 && board[i - 1][j] == board[i - 2][j] && board[i - 3][j] == 0 && board[i + 1][j] == 0 && board[i][j + 1] == board[i - 1][j] && board[i][j + 1] == num) {
		score += 70;
	}
	if (board[i][j + 1] == board[i][j + 2] && board[i][j + 3] == 0 && board[i][j - 1] == 0 && board[i - 1][j] == board[i - 2][j] && board[i - 3][j] == 0 && board[i + 1][j] == 0 && board[i][j + 1] == board[i - 1][j] && board[i][j + 1] == num_) {
		score += 70;
	}
	return score;
}

int lscore4(int i, int j) {
	int score = 0;
	if (board[i][j + 1] == board[i][j + 2] && board[i][j + 3] == 0 && board[i][j - 1] == 0 && board[i + 1][j] == board[i + 2][j] && board[i + 3][j] == 0 && board[i - 1][j] == 0 && board[i][j + 1] == board[i + 1][j] && board[i][j + 1] == num) {
		score += 70;
	}
	if (board[i][j + 1] == board[i][j + 2] && board[i][j + 3] == 0 && board[i][j - 1] == 0 && board[i + 1][j] == board[i + 2][j] && board[i + 3][j] == 0 && board[i - 1][j] == 0 && board[i][j + 1] == board[i + 1][j] && board[i][j + 1] == num_) {
		score += 70;
	}
	return score;
}

int yscore1(int i, int j) {
	int score = 0;
	if (board[i][j - 1] == board[i][j - 2] && board[i][j - 3] == 0 && board[i][j + 1] == 0 && board[i + 1][j + 1] == board[i + 2][j + 2] && board[i + 3][j + 3] == 0 && board[i - 1][j - 1] == 0 && board[i][j - 1] == board[i + 1][j + 1] && board[i][j - 1] == num) {
		score += 70;
	}
	if (board[i][j - 1] == board[i][j - 2] && board[i][j - 3] == 0 && board[i][j + 1] == 0 && board[i + 1][j + 1] == board[i + 2][j + 2] && board[i + 3][j + 3] == 0 && board[i - 1][j - 1] == 0 && board[i][j - 1] == board[i + 1][j + 1] && board[i][j - 1] == num_) {
		score += 70;
	}
	return score;
}

int yscore2(int i, int j) {
	int score = 0;
	if (board[i][j - 1] == board[i][j - 2] && board[i][j - 3] == 0 && board[i][j + 1] == 0 && board[i - 1][j + 1] == board[i - 2][j + 2] && board[i - 3][j + 3] == 0 && board[i + 1][j - 1] == 0 && board[i][j - 1] == board[i - 1][j + 1] && board[i][j - 1] == num) {
		score += 70;
	}
	if (board[i][j - 1] == board[i][j - 2] && board[i][j - 3] == 0 && board[i][j + 1] == 0 && board[i - 1][j + 1] == board[i - 2][j + 2] && board[i - 3][j + 3] == 0 && board[i + 1][j - 1] == 0 && board[i][j - 1] == board[i - 1][j + 1] && board[i][j - 1] == num_) {
		score += 70;
	}
	return score;
}

int yscore3(int i, int j) {
	int score = 0;
	if (board[i][j + 1] == board[i][j + 2] && board[i][j + 3] == 0 && board[i][j - 1] == 0 && board[i - 1][j - 1] == board[i - 2][j - 2] && board[i - 3][j - 3] == 0 && board[i + 1][j + 1] == 0 && board[i][j + 1] == board[i - 1][j - 1] && board[i][j + 1] == num) {
		score += 70;
	}
	if (board[i][j + 1] == board[i][j + 2] && board[i][j + 3] == 0 && board[i][j - 1] == 0 && board[i - 1][j - 1] == board[i - 2][j - 2] && board[i - 3][j - 3] == 0 && board[i + 1][j + 1] == 0 && board[i][j + 1] == board[i - 1][j - 1] && board[i][j + 1] == num_) {
		score += 70;
	}
	return score;
}

int yscore4(int i, int j) {
	int score = 0;
	if (board[i][j + 1] == board[i][j + 2] && board[i][j + 3] == 0 && board[i][j - 1] == 0 && board[i + 1][j - 1] == board[i + 2][j - 2] && board[i + 3][j - 3] == 0 && board[i - 1][j + 1] == 0 && board[i][j + 1] == board[i + 1][j - 1] && board[i][j + 1] == num) {
		score += 70;
	}
	if (board[i][j + 1] == board[i][j + 2] && board[i][j + 3] == 0 && board[i][j - 1] == 0 && board[i + 1][j - 1] == board[i + 2][j - 2] && board[i + 3][j - 3] == 0 && board[i - 1][j + 1] == 0 && board[i][j + 1] == board[i + 1][j - 1] && board[i][j + 1] == num_) {
		score += 70;
	}
	return score;
}

int yscore5(int i, int j) {
	int score = 0;
	if (board[i- 1][j ] == board[i - 2][j] && board[i - 3][j] == 0 && board[i + 1][j] == 0 && board[i + 1][j + 1] == board[i + 2][j + 2] && board[i + 3][j + 3] == 0 && board[i - 1][j - 1] == 0 && board[i- 1][j ] == board[i + 1][j + 1] && board[i- 1][j ] == num) {
		score += 70;
	}
	if (board[i- 1][j ] == board[i - 2][j] && board[i- 3][j ] == 0 && board[i + 1][j] == 0 && board[i + 1][j + 1] == board[i + 2][j + 2] && board[i + 3][j + 3] == 0 && board[i - 1][j - 1] == 0 && board[i - 1][j] == board[i + 1][j + 1] && board[i- 1][j ] == num_) {
		score += 70;
	}
	return score;
}

int yscore6(int i, int j) {
	int score = 0;

	if (board[i + 1][j] == board[i + 2][j] && board[i + 3][j] == 0 && board[i - 1][j] == 0 && board[i - 1][j + 1] == board[i - 2][j + 2] && board[i - 3][j + 3] == 0 && board[i + 1][j - 1] == 0 && board[i + 1][j] == board[i - 1][j + 1] && board[i + 1][j] == num) {
		score += 70;
	}
	if (board[i + 1][j] == board[i + 2][j] && board[i + 3][j] == 0 && board[i - 1][j] == 0 && board[i - 1][j + 1] == board[i - 2][j + 2] && board[i - 3][j + 3] == 0 && board[i + 1][j - 1] == 0 && board[i + 1][j] == board[i - 1][j + 1] && board[i + 1][j] == num_) {
		score += 70;
	}
	return score;
}

int yscore7(int i, int j) {
	int score = 0;
	if (board[i + 1][j] == board[i + 2][j] && board[i + 3][j] == 0 && board[i - 1][j ] == 0 && board[i - 1][j - 1] == board[i - 2][j - 2] && board[i - 3][j - 3] == 0 && board[i + 1][j + 1] == 0 && board[i + 1][j ] == board[i - 1][j - 1] && board[i + 1][j ] == num) {
		score += 70;
	}
	if (board[i + 1][j] == board[i + 2][j ] && board[i + 3][j] == 0 && board[i - 1][j ] == 0 && board[i - 1][j - 1] == board[i - 2][j - 2] && board[i - 3][j - 3] == 0 && board[i + 1][j + 1] == 0 && board[i + 1][j] == board[i - 1][j - 1] && board[i + 1][j ] == num_) {
		score += 70;
	}
	return score;
}

int yscore8(int i, int j) {
	int score = 0;

	if (board[i - 1][j] == board[i - 2][j] && board[i - 3][j] == 0 && board[i + 1][j] == 0 && board[i + 1][j - 1] == board[i + 2][j - 2] && board[i + 3][j - 3] == 0 && board[i - 1][j + 1] == 0 && board[i - 1][j] == board[i + 1][j - 1] && board[i - 1][j] == num) {
		score += 70;
	}
	if (board[i - 1][j] == board[i - 2][j] && board[i - 3][j] == 0 && board[i + 1][j] == 0 && board[i + 1][j - 1] == board[i + 2][j - 2] && board[i + 3][j - 3] == 0 && board[i - 1][j + 1] == 0 && board[i - 1][j] == board[i + 1][j - 1] && board[i - 1][j] == num_) {
		score += 70;
	}
	return score;
}

int xscore1(int i, int j) {
	int score = 0;
	if (board[i - 1][j - 1] == board[i - 1][j - 2] && board[i - 1][j - 3] == 0 && board[i + 1][j + 1] == 0 && board[i + 1][j - 1] == board[i + 2][j - 2] && board[i + 3][j - 3] == 0 && board[i - 1][j + 1] == 0 && board[i - 1][j - 1] == board[i + 1][j - 1] && board[i - 1][j - 1] == num) {
		score += 70;
	}
	if (board[i - 1][j - 1] == board[i - 1][j - 2] && board[i - 1][j - 3] == 0 && board[i + 1][j + 1] == 0 && board[i + 1][j - 1] == board[i + 2][j - 2] && board[i + 3][j - 3] == 0 && board[i - 1][j + 1] == 0 && board[i - 1][j - 1] == board[i + 1][j - 1] && board[i - 1][j - 1] == num_) {
		score += 70;
	}
	return score;
}//v

int xscore2(int i, int j) {
	int score = 0;
	if (board[i + 1][j + 1] == board[i + 1][j + 2] && board[i + 1][j + 3] == 0 && board[i - 1][j - 1] == 0 && board[i - 1][j + 1] == board[i - 2][j + 2] && board[i - 3][j + 3] == 0 && board[i + 1][j - 1] == 0 && board[i + 1][j + 1] == board[i - 1][j + 1] && board[i + 1][j + 1] == num) {
		score += 70;
	}
	if (board[i + 1][j + 1] == board[i + 1][j + 2] && board[i + 1][j + 3] == 0 && board[i - 1][j - 1] == 0 && board[i - 1][j + 1] == board[i - 2][j + 2] && board[i - 3][j + 3] == 0 && board[i + 1][j - 1] == 0 && board[i + 1][j + 1] == board[i - 1][j + 1] && board[i + 1][j + 1] == num_) {
		score += 70;
	}
	return score;
}// ^

int xscore3(int i, int j) {
	int score = 0;
	if (board[i - 1][j + 1] == board[i - 2][j + 2] && board[i - 3][j + 3] == 0 && board[i + 1][j - 1] == 0 && board[i - 1][j - 1] == board[i - 2][j - 2] && board[i - 3][j - 3] == 0 && board[i + 1][j + 1] == 0 && board[i - 1][j + 1] == board[i - 1][j - 1] && board[i - 1][j + 1] == num) {
		score += 70;
	}
	if (board[i - 1][j + 1] == board[i - 2][j + 2] && board[i - 3][j + 3] == 0 && board[i + 1][j - 1] == 0 && board[i - 1][j - 1] == board[i - 2][j - 2] && board[i - 3][j - 3] == 0 && board[i + 1][j + 1] == 0 && board[i - 1][j + 1] == board[i - 1][j - 1] && board[i - 1][j + 1] == num_) {
		score += 70;
	}
	return score;
}

int xscore4(int i, int j) {
	int score = 0;
	if (board[i + 1][j - 1] == board[i + 2][j - 2] && board[i + 3][j - 3] == 0 && board[i - 1][j + 1] == 0 && board[i + 1][j + 1] == board[i + 2][j + 2] && board[i + 3][j + 3] == 0 && board[i - 1][j - 1] == 0 && board[i + 1][j - 1] == board[i + 1][j + 1] && board[i + 1][j - 1] == num) {
		score += 70;
	}
	if (board[i + 1][j - 1] == board[i + 2][j - 2] && board[i + 3][j - 3] == 0 && board[i - 1][j + 1] == 0 && board[i + 1][j + 1] == board[i + 2][j + 2] && board[i + 3][j + 3] == 0 && board[i - 1][j - 1] == 0 && board[i + 1][j - 1] == board[i + 1][j + 1] && board[i + 1][j - 1] == num_) {
		score += 70;
	}
	return score;
}

//v l y x 型

int givescore(int i, int j) {
	int score = 0;
	num_ = (-1) * num;
	if (i <= 5 && j <= 5) {
		score += score2(i, j);
		score += score4(i, j);
		score += score8(i, j);
		score += vscore4(i, j);
		score += lscore4(i, j);
		score += vscore8(i, j);
	}
	if (i >= 5 && i <= 11 && j <= 5) {
		score += score1(i, j);
		score += score2(i, j);
		score += score4(i, j);
		score += score7(i, j);
		score += score8(i, j);
		score += vscore3(i, j);
		score += vscore4(i, j);
		score += lscore3(i, j);
		score += lscore4(i, j);
		score += vscore7(i, j);
		score += vscore8(i, j);
		score += yscore5(i, j);
		score += yscore6(i, j);
		score += xscore2(i, j);
	}
	if (i >= 11 && j <= 5) {
		score += score1(i, j);
		score += score4(i, j);
		score += score7(i, j);
		score += vscore3(i, j);
		score += lscore3(i, j);
		score += vscore7(i, j);
	}
	if (i <= 5 && j >= 5 && j <= 11) {
		score += score2(i, j);
		score += score3(i, j);
		score += score4(i, j);
		score += score6(i, j);
		score += score8(i, j);
		score += vscore1(i, j);
		score += vscore4(i, j);
		score += lscore1(i, j);
		score += lscore4(i, j);
		score += yscore1(i, j);
		score += yscore4(i, j);
		score += vscore5(i, j);
		score += vscore8(i, j);
		score += xscore4(i, j);
	}
	if (i >= 11 && j >= 5 && j <= 11) {
		score += score1(i, j);
		score += score3(i, j);
		score += score4(i, j);
		score += score5(i, j);
		score += score7(i, j);
		score += vscore2(i, j);
		score += vscore3(i, j);
		score += lscore2(i, j);
		score += lscore3(i, j);
		score += yscore2(i, j);
		score += yscore3(i, j);
		score += vscore6(i, j);
		score += vscore7(i, j);
		score += xscore3(i, j);
	}
	if (i <= 5 && j >= 11) {
		score += score2(i, j);
		score += score3(i, j);
		score += score6(i, j);
		score += vscore1(i, j);
		score += lscore1(i, j);
		score += vscore5(i, j);
	}
	if (i >= 5 && i <= 11 && j >= 11) {
		score += score1(i, j);
		score += score2(i, j);
		score += score3(i, j);
		score += score5(i, j);
		score += score6(i, j);
		score += vscore1(i, j);
		score += vscore2(i, j);
		score += lscore1(i, j);
		score += lscore2(i, j);
		score += vscore5(i, j);
		score += vscore6(i, j);
		score += yscore7(i, j);
		score += yscore8(i, j);
		score += xscore1(i, j);
	}
	if (i >= 11 && j >= 11) {
		score += score1(i, j);
		score += score3(i, j);
		score += score5(i, j);
		score += vscore2(i, j);
		score += lscore2(i, j);
		score += vscore6(i, j);
	}
	else {
		score += score1(i, j);
		score += score2(i, j);
		score += score3(i, j);
		score += score4(i, j);
		score += score5(i, j);
		score += score6(i, j);
		score += score7(i, j);
		score += score8(i, j);
		score += vscore1(i, j);
		score += vscore2(i, j);
		score += vscore3(i, j);
		score += vscore4(i, j);
		score += vscore5(i, j);
		score += vscore6(i, j);
		score += vscore7(i, j);
		score += vscore8(i, j);
		score += lscore1(i, j);
		score += lscore2(i, j);
		score += lscore3(i, j);
		score += lscore4(i, j);
		score += yscore1(i, j);
		score += yscore2(i, j);
		score += yscore3(i, j);
		score += yscore4(i, j);
		score += yscore5(i, j);
		score += yscore6(i, j);
		score += yscore7(i, j);
		score += yscore8(i, j);
		score += xscore1(i, j);
		score += xscore2(i, j);
		score += xscore3(i, j);
		score += xscore4(i, j);
	}
		return score;
	}

void pveai() {
	int ii = 0;
	int jj = 0;
	for (int i = 0; i < 17; i++) {
		for (int j = 0; j < 17; j++) {
			score[i][j] = 0;
		}
	}

	for (int i = 1; i <= 15; i++) {                      //根据距离中心远近给予分数
		for (int j = 1; j <= 15; j++) {
			if (board[i][j] == 0) {
			ii = i;
			jj = j;
			if (ii > 8) {
				ii = 16 - ii;
			}
			if (jj > 8) {
				jj = 16 - jj;
			}
			score[i][j] = ii + jj;
			}
		}
	}

	for (int i = 1; i < 17; i++) {
		for (int j = 1; j < 17; j++) {
			if (board[i][j] == 0) {
				score[i][j] += givescore(i, j);
			}
		}
	}

	int max=0;
	int maxx=0;
	int maxy=0;
	for (int i = 1; i < 17; i++) {
		for (int j = 1; j < 17; j++) {
			if (max<score[i][j]) {
				max = score[i][j];
				maxx = i;
				maxy = j;
			}
		}
	}
	for (int i = 1; i < 16; i++) {
		for (int j = 1; j < 16; j++) {
			printf("%d\t", score[j][i]);
		}printf("\n");
	}printf("\n");
	x = returnposition(maxx);
	y = returnposition(maxy);
}

void road1() {
	FILE* p;
	p = fopen("../fiveclass\\rem.txt", "w");
	MOUSEMSG m;
	void releasecapture();
	int check = 0;
	while (true)
	{
		m = GetMouseMsg();
		if (m.uMsg == WM_LBUTTONDOWN) {
			a = getposition(m.x);
			b = getposition(m.y);
			x = m.x;
			y = m.y;
			if (a <1 || a > SIZE-2 || b < 1|| b > SIZE-2 ) {
				continue;
			}
			draw_piece(m.x,m.y);
		}
		check = check_over();
		if (check==1) {
			if (num == -1) {
				show_white_win();
				whitescore++;
			}
			else {
				show_black_win();
				blackscore++;
			}
			break;
			}
		}
}

void road2() {
	init_boardpve();
	draw_bk();
	showscore();
	FILE* p;
	p = fopen("../fiveclass\\rem.txt", "w");
	MOUSEMSG m;
	void releasecapture();
	int check = 0;
	int x2 = 0;
	int y2 = 0;
	while (true)
	{
		m = GetMouseMsg();
		if (m.uMsg == WM_LBUTTONDOWN) {
			a = getposition(m.x);
			b = getposition(m.y);
			x = m.x;
			y = m.y;
			if (a <1 || a > SIZE - 2 || b < 1 || b > SIZE - 2) {
				continue;
			}
			draw_piece(m.x, m.y);
			check = check_over();
			if (check == 1) {
				if (num == -1) {
					show_white_win();
					whitescore++;
				}
				else {
					show_black_win();
					blackscore++;
				}
				break;
			}
			if (point == 0) {
				pveai();
				draw_piece(x, y);
			}
		}
		check = check_over();
		if (check == 1) {
			if (num == -1) {
				show_white_win();
				whitescore++;
			}
			else {
				show_black_win();
				blackscore++;
			}
			break;
		}
	}
}

void road3(){
	MOUSEMSG m;
	void releasecapture();
	int check = 0;
	num = 1;
	int x3 = 0;
	int y3 = 0;
	int m3[100] = { 0 };
	int i = 0;
	int j = 0;
	FILE* p;
	p = fopen("../fiveclass\\rem.txt", "r");
	while (!feof(p)) {
		fscanf(p, "%d", &m3[j]);
		j++;
	}
	while (true)
	{
		m = GetMouseMsg();
		if (m.uMsg == WM_LBUTTONDOWN) {
			x3 = m3[i];
			y3 = m3[i + 1];
			draw_piece(x3, y3);

			printf("x3=%d\n", x3);
			printf("y3=%d\n", y3);
			i += 2;
		}

		check = check_over();
		if (check == 1) {
			if (num == -1) {
				show_white_win();
				whitescore++;
			}
			else {
				show_black_win();
				blackscore++;
			}
			break;
		}
	}
}

void roadeasy() {
	init_boardpve(/*900,900*/);
	draw_bk();
	showscore();
	FILE* p;
	p = fopen("../fiveclass\\rem.txt", "w");
	MOUSEMSG m;
	void releasecapture();
	int check = 0;
	int x2 = 0;
	int y2 = 0;
	int a_ = a;
	int b_ = b;
	while (true)
	{
		m = GetMouseMsg();
		if (m.uMsg == WM_LBUTTONDOWN) {
			a = getposition(m.x);
			b = getposition(m.y);
			x = m.x;
			y = m.y;
			if (a <1 || a > SIZE -2 || b < 1 || b > SIZE - 2) {
				continue;
			}
			draw_piece(m.x, m.y);
			check = check_over();
			if (check == 1) {
				if (num == -1) {
				show_white_win();
				whitescore++;
				}
				else {
				show_black_win();
				blackscore++;
				}
				break;
			}
			if (point== 0) {
			a_ = a;
			b_ = b;
			while (true) {
				int i = 1;
				i = pow(-1, a_);
				x2 = returnposition(a_+1*i);
				y2 = returnposition(b_+1*1);
				if (board[a_+1*i][b_+1*i]==0&&(a_+1*i)<15&&(b_+1*i)<15&& (a_+1 * i)>0&& (b_+1 * i)>0) {
					break;
				}
				a_+= i*pow(-1,b_);
				b_ += i*pow(-1,b_);
				if (a_ > 14 || a < 1 || b>14 || b < 1) {
					a_ = 1;
					b_ = 1;
				}
			}
			x = x2;
			y = y2;
			draw_piece(x2, y2);
			}
		}


		check = check_over();
		if (check == 1) {
			if (num == -1) {
				show_white_win();
				whitescore++;
			}
			else {
				show_black_win();
				blackscore++;
			}
			break;
		}

	}
}

int main() {
	initgraph(900, 1000, EX_SHOWCONSOLE);
	MOUSEMSG n;
	FILE* p;
	p = fopen("../fiveclass\\rem.txt", "w");
	while (true) {
		init_a();
		int z = 0;
		while (z==0) {
			void releasecapture();
			n = GetMouseMsg();
			if (n.uMsg == WM_LBUTTONDOWN && n.x > 400 && n.x < 700 && n.y < 270 && n.y>150) {
				init_board(/*900,900*/);
				draw_bk();
				showscore();
				road1();
				MOUSEMSG road1;
				while (true) {
					road1 = GetMouseMsg();
					if (road1.uMsg == WM_LBUTTONDOWN && road1.x > 700 && road1.x < 900 && road1.y < 1000 && road1.y>900) {
						z++;
						for (int i = 0; i < 17; i++) {
							for (int j = 0; j < 17; j++) {
								 board[j][i]=0;
							}
						}
						num = 1;
						break;
					}
				}
			}
			else if (n.uMsg == WM_LBUTTONDOWN && n.x > 400 && n.x < 700 && n.y < 420 && n.y>300) {
				init_choose();
				MOUSEMSG roadchoose;
				while (true) {
					roadchoose= GetMouseMsg();
					void releasecapture();
					if (roadchoose.uMsg == WM_LBUTTONDOWN && roadchoose.y < 1000 && roadchoose.y>500) {
						road2();
						break;
					}
					if (roadchoose.uMsg == WM_LBUTTONDOWN && roadchoose.y < 500 && roadchoose.y>0) {
						roadeasy();
						break;
					}
				}
				MOUSEMSG road2;
				while (true) {
					road2 = GetMouseMsg();
					if (road2.uMsg == WM_LBUTTONDOWN && road2.x > 700 && road2.x < 900 && road2.y < 1000 && road2.y>900) {
						z++;
						for (int i = 0; i < 17; i++) {
							for (int j = 0; j < 17; j++) {
								board[j][i] = 0;
							}
						}
						num = 1;
						break;
					}
				}
			}
			else if (n.uMsg == WM_LBUTTONDOWN && n.x > 400 && n.x < 700 && n.y < 570 && n.y>450) {
				init_board(/*900,900*/);
				draw_bk();
				road3();
				MOUSEMSG road3;
				while (true) {
					road3 = GetMouseMsg();
					if (road3.uMsg == WM_LBUTTONDOWN && road3.x > 700 && road3.x < 900 && road3.y < 1000 && road3.y>900) {
						z++;
						for (int i = 0; i < 17; i++) {
							for (int j = 0; j < 17; j++) {
								board[j][i] = 0;
							}
						}
						num = 1;
						break;
					}
				}
			}
			else if (n.uMsg == WM_LBUTTONDOWN && n.x > 800 && n.x < 900 && n.y < 33 && n.y>0) {
				return 0;
			}
		}
	}
	return 0;
}
#endif

#include "app.h"

int main() {
    gomoku::App app;
    app.Run();
    return 0;
}
