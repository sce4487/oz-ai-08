import asyncio # 에이싱크아이오

# 코루틴(coroutine) 
# 파이썬에서 비동기 프로그래밍을 구현하는 데 사용되는 함수 
# 일반 함수와 달리, 코루틴은 실행을 일시 중단하고 나중에 다시 시작할 수 있는 기능을 제공함 이를 통해 비동기 작업을 효율적으로 처리할 수 있음

# 코루틴 정의
async def hi():
    print("hi, Coroutine!")
    return "안녕, 코루틴!"

# [ 일반 함수 ]
# 함수 호출: function() 호출 시 await 키워드를 사용하여 코루틴을 실행
# 함수 호출 -> 함수 실행 -> 반환값

# [ 코루틴 함수(=비동기 함수) ]
# 함수 호출: async def function(): ... 호출 시 await 키워드를 사용하여 코루틴을 실행
# 함수 호출 -> 코루틴 객체 -> 객체 실행 -> 반환값
# print(hi())  # <coroutine object hi at 0x7f8c8c8c8c8c>

# 코루틴 객체 생성 및 실행
코루틴객체1 = hi()  # 코루틴 객체 생성
코루틴객체2 = hi()  # 코루틴 객체 생성

# 코루틴 객체 실행
asyncio.run(코루틴객체1)  # 코루틴 객체 실행
# ===========================================
async def hello():
    # 비동기 대기(I/O 시뮬레이션): await를 만나면 이벤트 루프에 제어권을 양보해 다른 코루틴이 먼저 실행됨
    await asyncio.sleep(2)
    print("await: 대기해! 양보해!")
    # return을 생략하면 코루틴 실행 완료 시(await hello() 결과) None을 반환함
    # None은 await hello()처럼 코루틴 실행이 끝났을 때 반환되는 결과입니다. await 없이 hello()만 호출하면 실행되지 않은 코루틴 객체(coroutine object) 자체가 반환됩니다.
