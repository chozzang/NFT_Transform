from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, WebDriverException, StaleElementReferenceException
import os
import time
import random
import pandas as pd
import sys
import openpyxl
import pyautogui
import traceback

def send_all_notifications(subject, message):
    """알림 출력 (콘솔에만)"""
    print(f"\n{'='*50}")
    print(f"알림: {subject}")
    print(f"내용: {message}")
    print(f"{'='*50}")

def log_error(log_file, error_msg):
    """에러 로그를 파일에 기록"""
    try:
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"\n[ERROR] {time.strftime('%Y-%m-%d %H:%M:%S')} - {error_msg}\n")
    except Exception as e:
        print(f"로그 기록 실패: {e}")

def initialize_driver():
    """웹드라이버 초기화"""
    try:
        options = webdriver.ChromeOptions()
        options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
        driver = webdriver.Chrome(options=options)
        return driver
    except Exception as e:
        print(f"드라이버 초기화 실패: {e}")
        return None

def safe_element_interaction(driver, by, value, action="click", text=None, timeout=30, retry_count=3):
    """안전한 요소 상호작용 함수"""
    for attempt in range(retry_count):
        try:
            element = WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((by, value))
            )
            
            if action == "click":
                element.click()
            elif action == "clear_and_send":
                element.clear()
                element.send_keys(Keys.CONTROL, "a")
                element.send_keys(Keys.DELETE)
                if text:
                    element.send_keys(text)
            elif action == "send_keys":
                if text:
                    element.send_keys(text)
            
            return True
            
        except (TimeoutException, NoSuchElementException, StaleElementReferenceException) as e:
            print(f"시도 {attempt + 1}/{retry_count} 실패: {e}")
            if attempt < retry_count - 1:
                time.sleep(random.uniform(2.0, 4.0))
                continue
            else:
                print(f"요소 상호작용 최종 실패: {value}")
                return False
        except Exception as e:
            print(f"예상치 못한 오류: {e}")
            return False

def wait_for_generation_complete(driver, timeout=180):
    """생성 완료 대기"""
    try:
        xpath = "//*[@id='material-library-v2']/div/div[1]/div[2]/div[1]/div[1]/div[2]/div"
        WebDriverWait(driver, timeout).until(
            EC.text_to_be_present_in_element((By.XPATH, xpath), "Generation Complete!")
        )
        print("Generation Complete! 텍스트 감지됨")
        return True
    except TimeoutException:
        print("생성 완료 대기 시간 초과")
        return False
    except Exception as e:
        print(f"생성 완료 대기 중 오류: {e}")
        return False

def download_images(driver, log_file, i, k):
    """이미지 다운로드"""
    download_success_count = 0
    
    for j in range(1, 5):
        try:
            print(f"이미지 {j} 다운로드 시도 중...")
            
            # 이미지 클릭
            if not safe_element_interaction(
                driver, 
                By.XPATH, 
                f"//*[@id='material-v2-result-content']/div[1]/div/div[2]/div/div[{j}]/button/div/div[1]/img"
            ):
                print(f"이미지 {j} 클릭 실패")
                continue
                
            print("이미지 클릭 성공")
            time.sleep(random.uniform(1.5, 2.5))
            
            # 첫 번째 다운로드 버튼 클릭
            if not safe_element_interaction(
                driver, 
                By.XPATH, 
                "//*[@id='result-preview']/div[1]/div[2]/div[3]/button"
            ):
                print(f"이미지 {j} 첫 번째 다운로드 버튼 클릭 실패")
                continue
                
            print("첫 번째 다운로드 버튼 클릭 성공")
            time.sleep(random.uniform(2.0, 4.0))
            
            # 두 번째 다운로드 버튼 클릭
            if not safe_element_interaction(
                driver, 
                By.XPATH, 
                "/html/body/div[35]/div/div/div[3]/button"
            ):
                print(f"이미지 {j} 두 번째 다운로드 버튼 클릭 실패")
                continue
                
            print("두 번째 다운로드 버튼 클릭 성공")
            time.sleep(random.uniform(2.0, 3.5))
            download_success_count += 1
            
        except Exception as e:
            error_msg = f"이미지 {j} 다운로드 중 오류: {e}"
            print(error_msg)
            log_error(log_file, error_msg)
            continue
    
    print(f"총 {download_success_count}/4개 이미지 다운로드 성공")
    return download_success_count > 0

def upload_background_image(driver, image_num, log_file):
    """배경 이미지 업로드 (1-80번) - 수동 작업 제거"""
    try:
        print(f"배경 이미지 {image_num}번 업로드 시작")
        
        if not safe_element_interaction(driver, By.XPATH, "//*[@id='generative-tools']/div[1]"):
            print("업로드 버튼 클릭 실패")
            return False
            
        print("업로드 버튼 클릭 성공")
        time.sleep(random.uniform(1.5, 3.5))
        
        # PyAutoGUI 작업
        # pyautogui.write("desktop")
        # pyautogui.press("enter")
        # time.sleep(1)
        # pyautogui.write("python")
        # pyautogui.press("enter")
        # time.sleep(1)
        testimage = f"testimage({image_num}).png"  # 1-80번 이미지
        pyautogui.write(testimage)
        pyautogui.press("enter")
        time.sleep(random.uniform(5.0, 7.0))
        
        print(f"배경 이미지 {image_num}번 업로드 완료")
        
        # 업로드 후 페이지 안정화 대기 (5-7초로 단축)
        print("업로드 후 페이지 안정화 대기 중...")
        time.sleep(random.uniform(5.0, 7.0))
        
        # 페이지가 준비되었는지 확인 (프롬프트 입력창이 활성화될 때까지 대기)
        try:
            WebDriverWait(driver, 30).until(
                EC.element_to_be_clickable((By.XPATH, "//*[@id='gen-fill-prompt']/div/div[1]/textarea"))
            )
            print("프롬프트 입력창이 준비되었습니다.")
        except TimeoutException:
            print("프롬프트 입력창 준비 대기 시간 초과 - 계속 진행")
        
        return True
        
    except Exception as e:
        error_msg = f"배경 이미지 {image_num}번 업로드 중 오류: {e}"
        print(error_msg)
        log_error(log_file, error_msg)
        return False

def get_last_completed_info(log_file):
    """로그 파일에서 마지막으로 완료된 정보 찾기"""
    if not os.path.exists(log_file):
        return 0, 0, 0  # i, k, last_bg_image
    
    try:
        with open(log_file, "r", encoding="utf-8") as f:
            content = f.read()
        
        import re
        # [숫자번째 줄 k=숫자 완료] 패턴 찾기
        pattern = r'\[(\d+)번째 줄 k=(\d+) 완료\]'
        matches = re.findall(pattern, content)
        
        # 배경 이미지 패턴 찾기
        bg_pattern = r'\[(\d+)번째 줄에서 배경이미지 (\d+)번으로 변경 완료\]'
        bg_matches = re.findall(bg_pattern, content)
        
        last_i, last_k, last_bg_image = 0, 0, 0
        
        if matches:
            last_match = matches[-1]
            last_i = int(last_match[0])
            last_k = int(last_match[1])
            print(f"로그에서 마지막 완료: {last_i}번째 줄, k={last_k}")
        else:
            print("완료된 작업이 로그에 없습니다.")
        
        if bg_matches:
            last_bg_match = bg_matches[-1]
            last_bg_image = int(last_bg_match[1])
            print(f"로그에서 마지막 배경 이미지: {last_bg_image}번")
        else:
            print("배경 이미지 변경 로그가 없습니다.")
            
        return last_i, last_k, last_bg_image
            
    except Exception as e:
        print(f"로그 파일 읽기 오류: {e}")
        return 0, 0, 0

def get_next_task(last_i, last_k, original_start):
    """다음 실행할 작업 계산"""
    if last_i == 0:  # 처음 실행
        return original_start, 1
    
    # 다음 작업 계산
    if last_k == 1:
        # k=1 완료 → k=2 실행
        return last_i, 2
    elif last_k == 2:
        # k=2 완료 → 다음 줄의 k=1 실행
        return last_i + 1, 1
    
    # 기본값
    return last_i + 1, 1

def should_upload_background(i, original_start, last_bg_image):
    """배경 이미지 업로드가 필요한지 확인"""
    if check_background_upload_needed(i, original_start):
        # 마지막 배경 이미지 다음 번호 계산 (1-80 순환)
        if last_bg_image == 0:
            # 첫 번째 배경 이미지 업로드
            current_image_num = 1
        else:
            # 마지막 배경 이미지 + 1 (80 다음은 1로 순환)
            current_image_num = (last_bg_image % 80) + 1
        
        # 마지막 배경 이미지와 다르면 업로드 필요
        if current_image_num != last_bg_image:
            return True, current_image_num
    
    return False, 0

def update_progress_log(log_file, i, k, total_end):
    """진행 상황을 기록하고 알림"""
    try:
        # 완료 기록을 output.txt에 추가 (기존 내용 유지)
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"\n[{i}번째 줄 k={k} 완료] {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        
        # 진행률 계산 및 알림 (10% 단위로)
        progress_percent = ((i - 1) / (total_end - 1)) * 100
        if progress_percent % 10 < 0.5:  # 대략 10% 단위마다
            send_all_notifications(
                f"진행률 {progress_percent:.1f}%",
                f"현재 진행률: {progress_percent:.1f}%\n현재 위치: {i}번째 줄\n전체: {i}/{total_end-1}"
            )
        
        print(f"진행 상황 기록: {i}번째 줄 k={k} 완료")
        
    except Exception as e:
        print(f"진행 상황 로그 기록 실패: {e}")

def check_background_upload_needed(i, original_start):
    """배경 이미지 업로드가 필요한지 확인"""
    return (i - original_start) % 10 == 0

def main():
    """메인 실행 함수"""
    # 초기 설정
    log_file = r"C:\Users\ani01\Desktop\python\output.txt"
    excel_file = r"C:\Users\ani01\Desktop\python\prompts.xlsx"
    
    # 시작 및 끝 줄 번호 설정
    original_start = 1
    original_end = 2250
    
    # 파일이 없으면 최초 1회 생성
    if not os.path.exists(log_file):
        with open(log_file, "w", encoding="utf-8") as f:
            f.write("이미지 생성 프롬프트 기록\n")
    
    # 마지막 완료된 정보 확인
    last_i, last_k, last_bg_image = get_last_completed_info(log_file)
    
    # 다음 실행할 작업 계산
    start_i, start_k = get_next_task(last_i, last_k, original_start)
    
    if start_i >= original_end:
        print("모든 작업이 이미 완료되었습니다!")
        send_all_notifications(
            "작업 완료",
            f"모든 작업이 완료되었습니다!\n처리 범위: {original_start}~{original_end-1}번째 줄"
        )
        return
    
    print(f"시작 지점: {start_i}번째 줄, k={start_k}")
    if last_bg_image > 0:
        print(f"마지막 배경 이미지: {last_bg_image}번")
    
    # 시작 알림
    send_all_notifications(
        "프로그램 시작",
        f"이미지 생성 자동화 프로그램이 시작되었습니다.\n시작 지점: {start_i}번째 줄, k={start_k}\n마지막 배경 이미지: {last_bg_image}번"
    )
    
    # 재시작 로그 기록
    if last_i > 0:
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"\n[RESTART] {time.strftime('%Y-%m-%d %H:%M:%S')} - {start_i}번째 줄 k={start_k}부터 재시작\n")
    
    # 드라이버 초기화
    driver = initialize_driver()
    if not driver:
        error_msg = "드라이버 초기화에 실패했습니다. 프로그램을 종료합니다."
        print(error_msg)
        send_all_notifications(
            "드라이버 오류",
            error_msg
        )
        return
    
    try:
        # 엑셀 데이터 불러오기
        df = pd.read_excel(excel_file)
        prompts = df.iloc[:, 0].dropna().tolist()
        
        # 메인 루프 - 각 프롬프트를 2번씩 반복
        for i in range(start_i, original_end):
            if i > len(prompts):
                print(f"{i}번째 줄은 엑셀에 존재하지 않습니다.")
                break
            
            prompt = prompts[i - 1]
            
            # ====== 배경 이미지 업로드를 반복문 시작 시점으로 이동 ======
            # 각 프롬프트 시작 전에 배경 이미지 업로드 필요 여부 확인
            need_upload, current_image_num = should_upload_background(i, original_start, last_bg_image)
            
            if need_upload:
                print(f"\n=== {i}번째 줄: 배경 이미지를 {current_image_num}번으로 변경 ===")
                
                upload_success = False
                for upload_retry in range(3):
                    try:
                        if upload_background_image(driver, current_image_num, log_file):
                            upload_success = True
                            break
                        else:
                            print(f"배경 이미지 {current_image_num}번 업로드 재시도 {upload_retry + 1}/3")
                            time.sleep(5)
                    except Exception as e:
                        print(f"배경 이미지 {current_image_num}번 업로드 예외: {e}")
                        if upload_retry < 2:
                            time.sleep(5)
                
                if upload_success:
                    print("배경 이미지 업로드 성공")
                    # 배경 이미지 변경 로그 기록
                    with open(log_file, "a", encoding="utf-8") as f:
                        f.write(f"\n[{i}번째 줄에서 배경이미지 {current_image_num}번으로 변경 완료] {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                    last_bg_image = current_image_num  # 현재 배경 이미지 번호 업데이트
                else:
                    error_msg = f"배경 이미지 {current_image_num}번 업로드 최종 실패 - 계속 진행"
                    print(error_msg)
                    send_all_notifications(
                        "업로드 실패",
                        error_msg
                    )
            
            # 각 프롬프트를 2번만 실행 (k=1, k=2)
            print(f"\n=== {i}번째 줄 프롬프트 ===")
            print(prompt)
            
            # k 루프만 실행 (1, 2) - 반복 제거
            k_range_start = start_k if i == start_i else 1
            for k in range(k_range_start, 3):  # 1, 2 
                start_time = time.time()
                success = False
                max_retries = 3
                
                for retry in range(max_retries):
                    try:
                        print(f"\n--- {i}번째 줄 k={k} (재시도: {retry + 1}/{max_retries}) ---")
                        
                        # 프롬프트 입력
                        if not safe_element_interaction(
                            driver, 
                            By.XPATH, 
                            "//*[@id='gen-fill-prompt']/div/div[1]/textarea",
                            action="clear_and_send",
                            text=prompt
                        ):
                            print("프롬프트 입력 실패")
                            continue
                            
                        print("프롬프트 입력 성공")
                        time.sleep(random.uniform(1.0, 3.0))
                        
                        # 생성 버튼 클릭
                        if not safe_element_interaction(driver, By.XPATH, "//*[@id='gen-fill-generate-btn']"):
                            print("생성 버튼 클릭 실패")
                            continue
                            
                        print("생성 버튼 클릭 성공")
                        
                        # 생성 완료 대기
                        if not wait_for_generation_complete(driver):
                            print("생성 완료 대기 실패")
                            continue
                            
                        time.sleep(random.uniform(6.5, 8.5))
                        print("생성 완료 후 대기 완료")
                        
                        # 이미지 다운로드 (4장)
                        if not download_images(driver, log_file, i, k):
                            print("이미지 다운로드 실패")
                            continue
                        
                        # 성공 시 완료 기록 (수정된 형식으로)
                        update_progress_log(log_file, i, k, original_end)
                        
                        success = True
                        break
                        
                    except Exception as e:
                        error_msg = f"{i}번째 줄 k={k} 중 오류 (재시도 {retry + 1}): {e}\n{traceback.format_exc()}"
                        print(error_msg)
                        log_error(log_file, error_msg)
                        
                        if retry < max_retries - 1:
                            print(f"5초 후 재시도합니다...")
                            time.sleep(5)
                        continue
                
                if not success:
                    error_msg = f"{i}번째 줄 k={k} 최종 실패 - 다음으로 진행"
                    print(error_msg)
                    log_error(log_file, error_msg)
                
                end_time = time.time()
                elapsed_time = end_time - start_time
                print(f"{i}번째 줄 k={k} 완료 시간: {elapsed_time:.2f}초")
                
                time.sleep(random.uniform(3.0, 5.0))
        
        # 정상 완료 알림
        send_all_notifications(
            "작업 완료",
            f"모든 작업이 정상적으로 완료되었습니다!\n처리 범위: {original_start}~{original_end-1}번째 줄"
        )
    
    except KeyboardInterrupt:
        error_msg = "사용자에 의해 프로그램이 중단되었습니다."
        print(f"\n{error_msg}")
        send_all_notifications(
            "프로그램 중단",
            error_msg
        )
    except Exception as e:
        error_msg = f"메인 루프에서 예상치 못한 오류: {e}\n{traceback.format_exc()}"
        print(error_msg)
        log_error(log_file, error_msg)
        send_all_notifications(
            "심각한 오류",
            error_msg
        )
    finally:
        try:
            driver.quit()
            print("드라이버가 정상적으로 종료되었습니다.")
        except:
            print("드라이버 종료 중 오류가 발생했습니다.")

def run_with_auto_restart():
    """프로그램 완전 자동 재시작 기능"""
    while True:
        try:
            print("=== 프로그램 시작 ===")
            main()
            print("=== 프로그램 정상 완료 ===")
            break  # 정상 완료시 루프 종료
            
        except KeyboardInterrupt:
            print("\n사용자에 의해 프로그램이 중단되었습니다.")
            break
            
        except Exception as e:
            error_msg = f"프로그램 전체 오류 발생: {e}"
            print(f"\n{error_msg}")
            print("10초 후 자동으로 재시작합니다...")
            
            # 알림 출력
            send_all_notifications(
                "프로그램 오류 재시작",
                f"{error_msg}\n10초 후 자동으로 재시작됩니다."
            )
            
            # 로그 기록
            log_file = r"C:\Users\ani01\Desktop\python\output.txt"
            try:
                with open(log_file, "a", encoding="utf-8") as f:
                    f.write(f"\n[CRITICAL ERROR] {time.strftime('%Y-%m-%d %H:%M:%S')} - 프로그램 전체 재시작: {e}\n")
            except:
                pass
            
            time.sleep(10)  # 10초 대기 후 재시작
            print("프로그램을 재시작합니다...")

if __name__ == "__main__":
    # 완전 자동화 - 바로 자동 재시작 모드 실행
    print("자동 재시작 모드로 실행합니다.")
    print("프로그램이 오류로 중단되어도 자동으로 재시작됩니다.")
    print("완전 종료를 원하면 Ctrl+C를 누르세요.")
    run_with_auto_restart()