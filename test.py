"""Smallest check that the server stores, hides names, and guards the quiz: python3 test.py"""
import os, tempfile
import server

server.DB = os.path.join(tempfile.mkdtemp(), 'test.db')
os.environ.pop('TEACHER_PASSWORD', None)
pw = server.init()
row = {'student': 'Ann', 'qid': 'b1', 'kind': 'answer', 'attempt': 0, 'value': 'It will balance.', 'correct': 1, 'rating': 9, 'explanation': '=2*3'}

assert server.api('get', {}) == {'quiz': None, 'responses': [], 'teacher': False}
server.api('add', {'row': row})
server.api('add', {'row': {**row, 'student': 'Bob', 'correct': 0}})

seen = server.api('get', {'student': 'Ann'})['responses']
assert [r['student'] for r in seen] == ['Ann', ''], 'other students are anonymous'
assert seen[0]['rating'] == 5, 'rating is clamped to 1-5'
assert [r['student'] for r in server.api('get', {'password': pw})['responses']] == ['Ann', 'Bob']

quiz = {'title': 'T', 'roster': 'Ann\nBob', 'questions': []}
for bad in ({'quiz': quiz}, {'quiz': quiz, 'password': 'nope'}):
    try:
        server.api('setQuiz', bad)
        raise AssertionError('quiz saved without the teacher password')
    except PermissionError:
        pass
server.api('setQuiz', {'quiz': quiz, 'password': pw})
assert server.api('get', {})['quiz'] == quiz

for bad in ({**row, 'student': 'Mallory'}, {**row, 'kind': 'x'}, {**row, 'student': ''}):
    try:
        server.api('add', {'row': bad})
        raise AssertionError(f'accepted {bad}')
    except ValueError:
        pass
png = 'data:image/png;base64,iVBORw0KGgo='
pic = server.api('addImage', {'data': png, 'password': pw})['id']
assert server.api('image', {'id': pic}) == {'data': png}
assert server.api('image', {'id': 'nope'}) == {'data': None}
for bad, err in (({'data': png}, PermissionError), ({'data': 'data:text/html;base64,PHNjcmlwdD4=', 'password': pw}, ValueError)):
    try:
        server.api('addImage', bad)
        raise AssertionError(f'accepted {bad}')
    except err:
        pass
print('ok')
