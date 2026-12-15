# 비동기식 프로그램
import asyncio
import time

async def task_a():
    print("A 시작")
    await asyncio.sleep(2)
    print("A 끝")

async def task_b():
    print("B 시작")
    await asyncio.sleep(2)
    print("B 끝")

async def main():
    coro1 = task_a()
    coro2 = task_b()

    # 이벤트 루프에 2개 코루틴 대기 / asyncio.run()은 객체 하나밖에 못 받음
    await asyncio.gather(coro1, coro2)

start = time.time()

main_coro = main()
asyncio.run(main_coro)

end = time.time()

print(f"실행 시간: {end - start:.4f}")