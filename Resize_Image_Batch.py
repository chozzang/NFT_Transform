import os
import glob
from PIL import Image
import time
import json
import hashlib
from datetime import datetime
from collections import defaultdict

    #---------------------------------------------------------------------------------------------#
    #---------------------------------------------------------------------------------------------#
    # 파일 리사이즈 3072 * 3072 프로그램
    # 경로입력 
    #  D:\images
    # 접두사 입력
    #  ARIMOA_NFT
    #---------------------------------------------------------------------------------------------#
    #---------------------------------------------------------------------------------------------#

def get_file_hash(file_path):
    """파일의 MD5 해시값을 계산"""
    hash_md5 = hashlib.md5()
    try:
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    except:
        return None

def load_processed_files(output_folder):
    """이미 처리된 파일 목록 로드"""
    processed_file = os.path.join(output_folder, 'processed_files.json')
    if os.path.exists(processed_file):
        try:
            with open(processed_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_processed_files(output_folder, processed_files):
    """처리된 파일 목록 저장"""
    processed_file = os.path.join(output_folder, 'processed_files.json')
    with open(processed_file, 'w', encoding='utf-8') as f:
        json.dump(processed_files, f, indent=2, ensure_ascii=False)

def get_batch_folder_path(output_folder, file_number, files_per_batch=1000):
    """파일 번호에 따른 배치 폴더 경로 생성"""
    batch_start = ((file_number - 1) // files_per_batch) * files_per_batch + 1
    batch_end = batch_start + files_per_batch - 1
    
    batch_folder_name = f"batch_{batch_start:04d}_{batch_end:04d}"
    batch_folder_path = os.path.join(output_folder, batch_folder_name)
    
    # 폴더가 없으면 생성
    os.makedirs(batch_folder_path, exist_ok=True)
    
    return batch_folder_path

def get_next_file_number(output_folder, prefix):
    """다음 파일 번호 계산 (모든 배치 폴더에서 검색)"""
    if not os.path.exists(output_folder):
        return 1
    
    max_number = 0
    
    # 모든 배치 폴더에서 기존 파일들 검색
    for item in os.listdir(output_folder):
        item_path = os.path.join(output_folder, item)
        if os.path.isdir(item_path) and item.startswith('batch_'):
            # 배치 폴더 안의 파일들 검색
            batch_files = glob.glob(os.path.join(item_path, f"{prefix}_*.png"))
            
            for file_path in batch_files:
                filename = os.path.basename(file_path)
                try:
                    # prefix_0001.png에서 숫자 부분 추출
                    number_part = filename.replace(f"{prefix}_", "").replace(".png", "")
                    number = int(number_part)
                    max_number = max(max_number, number)
                except:
                    continue
    
    return max_number + 1

def find_new_images(root_folder, processed_files):
    """새로 추가된 이미지 파일들만 찾기"""
    image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}
    new_folder_images = defaultdict(list)
    skipped_count = 0
    
    print("🔍 새로 추가된 이미지 파일들을 탐색 중...")
    
    for current_folder, subfolders, files in os.walk(root_folder):
        # 변환 결과 폴더는 제외
        if 'converted_images' in current_folder:
            continue
            
        new_images = []
        for file in files:
            file_ext = os.path.splitext(file)[1].lower()
            if file_ext in image_extensions:
                file_path = os.path.join(current_folder, file)
                file_hash = get_file_hash(file_path)
                
                # 이미 처리된 파일인지 확인
                if file_hash and file_hash in processed_files:
                    skipped_count += 1
                    continue
                
                new_images.append(file_path)
        
        if new_images:
            relative_path = os.path.relpath(current_folder, root_folder)
            if relative_path == '.':
                relative_path = '루트 폴더'
            new_folder_images[relative_path] = new_images
            print(f"  📁 {relative_path}: {len(new_images)}개 새 이미지 발견")
    
    if skipped_count > 0:
        print(f"  ⏭️  이미 처리된 파일 {skipped_count}개 건너뜀")
    
    return dict(new_folder_images)

def convert_images_incremental(root_folder, new_name_prefix, mode='incremental'):
    """
    증분 처리 모드로 이미지 변환
    
    Args:
        root_folder (str): 루트 폴더 경로
        new_name_prefix (str): 파일명 접두사
        mode (str): 'incremental' (증분처리) 또는 'full' (전체처리)
    """
    
    start_time = time.time()
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    print(f"🚀 이미지 변환 시작 ({'증분 처리' if mode == 'incremental' else '전체 처리'})")
    print(f"⏰ 시작 시간: {current_time}")
    print(f"📂 루트 폴더: {root_folder}")
    print("=" * 60)
    
    # 루트 폴더 확인
    if not os.path.exists(root_folder):
        print(f"❌ 오류: 폴더 '{root_folder}'가 존재하지 않습니다.")
        return
    
    # 결과 저장 폴더 생성
    output_folder = os.path.join(root_folder, 'converted_images')
    os.makedirs(output_folder, exist_ok=True)
    
    # 처리된 파일 목록 로드
    processed_files = load_processed_files(output_folder) if mode == 'incremental' else {}
    
    # 다음 파일 번호 계산
    next_number = get_next_file_number(output_folder, new_name_prefix)
    
    if mode == 'incremental':
        print(f"📋 이전에 처리된 파일: {len(processed_files)}개")
        print(f"🔢 다음 파일 번호: {next_number:04d}")
        
        # 새 이미지만 찾기
        folder_images = find_new_images(root_folder, processed_files)
        if not folder_images:
            print("✅ 처리할 새로운 이미지가 없습니다!")
            return
    else:
        # 전체 처리 모드
        folder_images = {}
        image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}
        
        for current_folder, subfolders, files in os.walk(root_folder):
            if 'converted_images' in current_folder:
                continue
                
            image_files = []
            for file in files:
                file_ext = os.path.splitext(file)[1].lower()
                if file_ext in image_extensions:
                    image_files.append(os.path.join(current_folder, file))
            
            if image_files:
                relative_path = os.path.relpath(current_folder, root_folder)
                if relative_path == '.':
                    relative_path = '루트 폴더'
                folder_images[relative_path] = image_files
    
    # 로그 파일 생성
    log_suffix = 'incremental' if mode == 'incremental' else 'full'
    log_file = os.path.join(output_folder, f'conversion_log_{log_suffix}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.txt')
    
    # 전체 통계
    total_images = sum(len(images) for images in folder_images.values())
    print(f"\n📊 {'새로 발견된' if mode == 'incremental' else '전체'} 이미지:")
    print(f"   폴더 수: {len(folder_images)}개")
    print(f"   이미지 수: {total_images}개")
    print(f"💾 저장 위치: {output_folder}")
    print("-" * 60)
    
    if total_images == 0:
        print("처리할 이미지가 없습니다.")
        return
    
    # 변환 처리
    global_counter = next_number
    folder_stats = {}
    total_success = 0
    total_errors = 0
    error_files = []
    
    with open(log_file, 'w', encoding='utf-8') as log:
        log.write(f"=== 이미지 변환 로그 (PNG, {mode}) ===\n")
        log.write(f"시작 시간: {current_time}\n")
        log.write(f"루트 폴더: {root_folder}\n")
        log.write(f"시작 번호: {next_number:04d}\n")
        log.write(f"처리 모드: {'증분 처리' if mode == 'incremental' else '전체 처리'}\n")
        log.write(f"{'새로운' if mode == 'incremental' else '전체'} 폴더 수: {len(folder_images)}개\n")
        log.write(f"{'새로운' if mode == 'incremental' else '전체'} 이미지 수: {total_images}개\n")
        log.write("=" * 60 + "\n\n")
        
        # 각 폴더별로 처리
        for folder_idx, (folder_path, image_files) in enumerate(folder_images.items(), 1):
            print(f"\n📁 [{folder_idx}/{len(folder_images)}] {folder_path} 처리 중...")
            log.write(f"[폴더 {folder_idx}] {folder_path}\n")
            log.write(f"{'새로운' if mode == 'incremental' else ''} 이미지: {len(image_files)}개\n")
            
            folder_success = 0
            folder_errors = 0
            folder_start_time = time.time()
            
            # 폴더 내 이미지들 처리
            for img_idx, image_path in enumerate(image_files, 1):
                try:
                    filename = os.path.basename(image_path)
                    print(f"  🔄 [{img_idx}/{len(image_files)}] {filename}")
                    
                    # 이미지 열기
                    with Image.open(image_path) as img:
                        # 크기 확인
                        original_size = img.size
                        if original_size != (1536, 1536):
                            print(f"    ⚠️  크기: {original_size[0]}×{original_size[1]} (1536×1536 아님)")
                        
                        # RGBA 모드 유지 (투명도 보존) 또는 RGB 변환
                        if img.mode in ('RGBA', 'LA'):
                            # 투명도가 있는 경우 그대로 유지
                            pass
                        elif img.mode != 'RGB':
                            # 다른 모드는 RGB로 변환
                            img = img.convert('RGB')
                        
                        # 리사이즈
                        resized_img = img.resize((3072, 3072), Image.Resampling.LANCZOS)
                        
                        # 배치 폴더 경로 계산
                        batch_folder = get_batch_folder_path(output_folder, global_counter)
                        batch_name = os.path.basename(batch_folder)
                        
                        # 새 파일명으로 저장 (PNG)
                        new_filename = f"{new_name_prefix}_{global_counter:04d}.png"
                        new_filepath = os.path.join(batch_folder, new_filename)
                        
                        resized_img.save(new_filepath, 'PNG', optimize=True, compress_level=6)
                        
                        # 처리된 파일 목록에 추가
                        file_hash = get_file_hash(image_path)
                        if file_hash:
                            processed_files[file_hash] = {
                                'original_path': image_path,
                                'converted_name': new_filename,
                                'batch_folder': batch_name,
                                'processed_time': datetime.now().isoformat()
                            }
                        
                        print(f"    ✅ → {batch_name}/{new_filename}")
                        log.write(f"  ✅ {filename} → {batch_name}/{new_filename}\n")
                        
                        folder_success += 1
                        global_counter += 1

                        # 🆕 여기에 추가: 파일 하나 완료시마다 JSON 저장
                        save_processed_files(output_folder, processed_files)
                        
                except Exception as e:
                    error_msg = f"{filename}: {str(e)}"
                    print(f"    ❌ 오류: {error_msg}")
                    log.write(f"  ❌ 오류: {error_msg}\n")
                    error_files.append(f"{folder_path}/{filename}: {str(e)}")
                    folder_errors += 1
            
            # 폴더별 결과 기록
            folder_elapsed = time.time() - folder_start_time
            folder_stats[folder_path] = {
                'total': len(image_files),
                'success': folder_success,
                'errors': folder_errors,
                'time': folder_elapsed
            }
            
            total_success += folder_success
            total_errors += folder_errors
            
            print(f"  📊 폴더 완료: 성공 {folder_success}개, 실패 {folder_errors}개 ({folder_elapsed:.1f}초)")
            log.write(f"폴더 결과: 성공 {folder_success}개, 실패 {folder_errors}개, 소요시간 {folder_elapsed:.1f}초\n")
            log.write("-" * 40 + "\n\n")
        
        # 처리된 파일 목록 저장 (폴더 성공하면 json기록)
        # save_processed_files(output_folder, processed_files)
        
        # 최종 결과
        total_elapsed = time.time() - start_time
        end_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        print("\n" + "=" * 60)
        print(f"🎉 {'증분' if mode == 'incremental' else '전체'} 변환 완료!")
        print(f"⏰ 완료 시간: {end_time}")
        print(f"⏱️  소요 시간: {total_elapsed:.2f}초")
        print(f"✅ 새로 처리된 파일: {total_success}개")
        if total_errors > 0:
            print(f"❌ 실패: {total_errors}개")
        print(f"📊 전체 처리된 파일: {len(processed_files)}개")
        print(f"📂 결과 폴더: {output_folder}")
        
        # 폴더별 상세 결과
        if folder_stats:
            print(f"\n📋 폴더별 처리 결과:")
            for folder_path, stats in folder_stats.items():
                success_rate = (stats['success'] / stats['total']) * 100 if stats['total'] > 0 else 0
                print(f"  📁 {folder_path}")
                print(f"     성공: {stats['success']}/{stats['total']}개 ({success_rate:.1f}%)")
                print(f"     시간: {stats['time']:.1f}초")
        
        # 로그 파일에 최종 결과 기록
        log.write("=== 최종 결과 ===\n")
        log.write(f"완료 시간: {end_time}\n")
        log.write(f"총 소요 시간: {total_elapsed:.2f}초\n")
        log.write(f"새로 처리된 파일: {total_success}개\n")
        log.write(f"실패: {total_errors}개\n")
        log.write(f"전체 처리된 파일: {len(processed_files)}개\n\n")
        
        if folder_stats:
            log.write("=== 폴더별 상세 결과 ===\n")
            for folder_path, stats in folder_stats.items():
                success_rate = (stats['success'] / stats['total']) * 100 if stats['total'] > 0 else 0
                log.write(f"[{folder_path}]\n")
                log.write(f"  성공: {stats['success']}/{stats['total']}개 ({success_rate:.1f}%)\n")
                log.write(f"  소요시간: {stats['time']:.1f}초\n\n")
        
        if error_files:
            log.write("=== 오류 발생 파일 목록 ===\n")
            for error in error_files:
                log.write(f"❌ {error}\n")
    
    print(f"📄 상세 로그: {log_file}")
    print(f"📋 처리 기록: {os.path.join(output_folder, 'processed_files.json')}")

# 사용 예시
if __name__ == "__main__":
    print("🔄 증분 처리 가능한 이미지 변환 도구 (PNG)")
    print("   1536×1536 → 3072×3072 PNG 변환")
    print("   📦 1000개씩 배치 폴더로 자동 정리")
    print("=" * 50)
    
    # 사용자 입력
    root_folder = input("📁 루트 폴더 경로: ").strip().strip('"')
    new_name = input("📝 파일명 접두사: ").strip()

    if not root_folder or not new_name:
        print("❌ 폴더 경로와 파일명 접두사를 모두 입력해주세요.")
    else:
        print("\n처리 모드를 선택하세요:")
        print("1. 증분 처리 (새로 추가된 파일만)")
        print("2. 전체 처리 (모든 파일 다시)")
        
        choice = input("선택 (1 또는 2): ").strip()
        
        if choice == '1':
            convert_images_incremental(root_folder, new_name, 'incremental')
        elif choice == '2':
            convert_images_incremental(root_folder, new_name, 'full')
        else:
            print("❌ 잘못된 선택입니다.")
        
    input("\n⏸️  엔터를 누르면 종료됩니다...")

