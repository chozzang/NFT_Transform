import os
import glob
import random
import shutil
import time
import json
import signal
import sys
from datetime import datetime
from collections import defaultdict

    #---------------------------------------------------------------------------------------------#
    #---------------------------------------------------------------------------------------------#
    # 리사이즈된 이미지들 랜덤으로 섞는 프로그램
    # 경로입력
    #  D:\images
    # 접두사 입력
    #  ARIMOA_NFT
    #---------------------------------------------------------------------------------------------#
    #---------------------------------------------------------------------------------------------#

class ShuffleManager:
    def __init__(self, root_folder):
        self.root_folder = root_folder
        self.converted_folder = os.path.join(root_folder, 'converted_images')
        self.interrupted = False
        self.current_progress_file = None
        
        # 중단 신호 처리
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def signal_handler(self, signum, frame):
        """Ctrl+C 등 중단 신호 처리"""
        print(f"\n⚠️  중단 신호 감지! 현재 상태를 저장하고 안전하게 종료합니다...")
        self.interrupted = True
    
    def save_progress(self, shuffled_folder, completed_index, total_count, shuffled_list, new_name_prefix):
        """진행상황 저장"""
        progress_data = {
            'shuffled_folder': shuffled_folder,
            'completed_index': completed_index,
            'total_count': total_count,
            'shuffled_list': shuffled_list,
            'new_name_prefix': new_name_prefix,
            'timestamp': datetime.now().isoformat(),
            'status': 'interrupted' if self.interrupted else 'completed'
        }
        
        progress_file = os.path.join(shuffled_folder, 'shuffle_progress.json')
        with open(progress_file, 'w', encoding='utf-8') as f:
            json.dump(progress_data, f, indent=2, ensure_ascii=False)
        
        self.current_progress_file = progress_file
        return progress_file
    
    def load_progress(self, shuffled_folder):
        """저장된 진행상황 로드"""
        progress_file = os.path.join(shuffled_folder, 'shuffle_progress.json')
        if os.path.exists(progress_file):
            try:
                with open(progress_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return None
        return None
    
    def find_incomplete_folders(self):
        """미완성된 섞기 폴더들 찾기"""
        if not os.path.exists(self.converted_folder):
            return []
        
        incomplete_folders = []
        for item in os.listdir(self.converted_folder):
            item_path = os.path.join(self.converted_folder, item)
            if os.path.isdir(item_path) and 'shuffled' in item:
                progress = self.load_progress(item_path)
                if progress and progress.get('status') == 'interrupted':
                    incomplete_folders.append((item_path, progress))
        
        return incomplete_folders
    
    def clean_incomplete_folder(self, folder_path):
        """미완성 폴더 정리"""
        try:
            shutil.rmtree(folder_path)
            print(f"🗑️  미완성 폴더 삭제: {os.path.basename(folder_path)}")
            return True
        except Exception as e:
            print(f"❌ 폴더 삭제 실패: {e}")
            return False

def find_batch_folders(root_folder):
    """converted_images 폴더에서 모든 배치 폴더 찾기"""
    converted_folder = os.path.join(root_folder, 'converted_images')
    if not os.path.exists(converted_folder):
        print(f"❌ 오류: '{converted_folder}' 폴더가 존재하지 않습니다.")
        return []
    
    batch_folders = []
    for item in os.listdir(converted_folder):
        item_path = os.path.join(converted_folder, item)
        if os.path.isdir(item_path) and item.startswith('batch_'):
            batch_folders.append(item_path)
    
    batch_folders.sort()  # 폴더명으로 정렬
    return batch_folders

def collect_all_images(batch_folders):
    """모든 배치 폴더에서 이미지 파일들 수집"""
    all_images = []
    image_extensions = {'.png', '.jpg', '.jpeg', '.bmp', '.webp'}
    
    print("🔍 배치 폴더에서 이미지 파일들 수집 중...")
    
    for folder_path in batch_folders:
        folder_name = os.path.basename(folder_path)
        images_in_folder = []
        
        for file in os.listdir(folder_path):
            file_path = os.path.join(folder_path, file)
            if os.path.isfile(file_path):
                file_ext = os.path.splitext(file)[1].lower()
                if file_ext in image_extensions:
                    images_in_folder.append(file_path)
        
        all_images.extend(images_in_folder)
        print(f"  📁 {folder_name}: {len(images_in_folder)}개 이미지")
    
    return all_images

def create_shuffled_folder(converted_folder, suffix="shuffled"):
    """섞인 이미지를 위한 새 폴더 생성"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    shuffled_folder = os.path.join(converted_folder, f'converted_images_{suffix}_{timestamp}')
    os.makedirs(shuffled_folder, exist_ok=True)
    return shuffled_folder

def create_batch_folder_in_shuffled(shuffled_folder, file_number, files_per_batch=1000):
    """섞인 폴더 안에 배치 폴더 생성"""
    batch_start = ((file_number - 1) // files_per_batch) * files_per_batch + 1
    batch_end = batch_start + files_per_batch - 1
    
    batch_folder_name = f"batch_{batch_start:04d}_{batch_end:04d}"
    batch_folder_path = os.path.join(shuffled_folder, batch_folder_name)
    
    # 폴더가 없으면 생성
    os.makedirs(batch_folder_path, exist_ok=True)
    
    return batch_folder_path

def copy_shuffled_images_with_resume(manager, all_images, shuffled_folder, new_name_prefix, start_index=1, files_per_batch=1000):
    """중단/재시작 가능한 이미지 복사"""
    print(f"\n🔄 섞인 이미지들을 새 폴더에 복사 중...")
    print(f"📁 대상 폴더: {os.path.basename(shuffled_folder)}")
    if start_index > 1:
        print(f"🔄 {start_index}번째부터 재시작...")
    
    total_images = len(all_images)
    success_count = 0
    error_count = 0
    error_files = []
    created_batches = []
    
    # 10개마다 진행상황 저장
    save_interval = 10
    
    for idx in range(start_index, total_images + 1):
        if manager.interrupted:
            print(f"\n⚠️  {idx-1}번째에서 중단되었습니다.")
            break
            
        try:
            original_path = all_images[idx - 1]  # 0-based index
            
            # 새 파일명 생성
            new_filename = f"{new_name_prefix}_{idx:04d}.png"
            
            # 해당하는 배치 폴더 생성/가져오기
            batch_folder = create_batch_folder_in_shuffled(shuffled_folder, idx, files_per_batch)
            batch_name = os.path.basename(batch_folder)
            
            # 배치 폴더 추적
            if batch_folder not in created_batches:
                created_batches.append(batch_folder)
                print(f"  📦 새 배치 폴더 생성: {batch_name}")
            
            # 새 파일 경로
            new_file_path = os.path.join(batch_folder, new_filename)
            
            # 이미 존재하는 파일은 건너뛰기 (재시작 시)
            if os.path.exists(new_file_path):
                success_count += 1
                continue
            
            # 파일 복사 (원본 유지)
            shutil.copy2(original_path, new_file_path)
            success_count += 1
            
            # 주기적으로 진행상황 저장
            if idx % save_interval == 0:
                manager.save_progress(shuffled_folder, idx, total_images, all_images, new_name_prefix)
                print(f"  💾 진행상황 저장: {idx}/{total_images} ({(idx/total_images)*100:.1f}%)")
            elif idx % 100 == 0:  # 100개마다 진행상황만 출력
                print(f"  📊 진행률: {idx}/{total_images} ({(idx/total_images)*100:.1f}%)")
                
        except Exception as e:
            error_msg = f"{os.path.basename(original_path) if 'original_path' in locals() else f'index_{idx}'}: {str(e)}"
            print(f"    ❌ 오류: {error_msg}")
            error_files.append(error_msg)
            error_count += 1
    
    # 최종 진행상황 저장 (완료 또는 중단)
    final_index = idx if manager.interrupted else total_images
    manager.save_progress(shuffled_folder, final_index, total_images, all_images, new_name_prefix)
    
    return success_count, error_count, error_files, created_batches, manager.interrupted

def shuffle_and_create_new_folder(root_folder, new_name_prefix, seed=None, folder_suffix="shuffled", resume_folder=None):
    """
    배치 폴더의 이미지들을 무작위로 섞어서 새 폴더에 복사 (중단/재시작 지원)
    """
    
    manager = ShuffleManager(root_folder)
    start_time = time.time()
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # 재시작 모드 확인
    is_resume = resume_folder is not None
    
    print(f"🎲 배치 폴더 이미지 섞기 {'(재시작)' if is_resume else '(새로 시작)'}")
    print(f"⏰ 시작 시간: {current_time}")
    print(f"📂 루트 폴더: {root_folder}")
    if seed is not None:
        print(f"🎯 랜덤 시드: {seed}")
    print("=" * 60)
    
    # 1. 배치 폴더 찾기
    batch_folders = find_batch_folders(root_folder)
    if not batch_folders:
        print("❌ 배치 폴더를 찾을 수 없습니다.")
        return
    
    # 2. 모든 이미지 수집
    all_images = collect_all_images(batch_folders)
    if not all_images:
        print("❌ 처리할 이미지가 없습니다.")
        return
    
    start_index = 1
    shuffled_folder = None
    
    if is_resume:
        # 재시작 모드
        shuffled_folder = resume_folder
        progress = manager.load_progress(shuffled_folder)
        if progress:
            start_index = progress['completed_index'] + 1
            all_images = progress['shuffled_list']  # 기존 섞인 순서 사용
            new_name_prefix = progress['new_name_prefix']
            print(f"🔄 재시작: {start_index}번째부터 계속")
        else:
            print("❌ 진행상황을 불러올 수 없습니다.")
            return
    else:
        # 새로 시작
        print(f"📊 수집된 이미지: {len(all_images)}개")
        
        # 새 폴더 생성
        converted_folder = os.path.join(root_folder, 'converted_images')
        shuffled_folder = create_shuffled_folder(converted_folder, folder_suffix)
        print(f"📁 새 폴더 생성: {os.path.basename(shuffled_folder)}")
        
        # 이미지 순서 섞기
        print(f"🎲 이미지 순서 섞는 중...")
        if seed is not None:
            random.seed(seed)
        
        random.shuffle(all_images)
        print(f"✅ {len(all_images)}개 이미지 순서 섞기 완료")
    
    # 3. 섞인 이미지들을 새 폴더에 복사
    success_count, error_count, error_files, created_batches, was_interrupted = copy_shuffled_images_with_resume(
        manager, all_images, shuffled_folder, new_name_prefix, start_index
    )
    
    # 4. 결과 출력
    total_elapsed = time.time() - start_time
    end_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    print("\n" + "=" * 60)
    if was_interrupted:
        print(f"⚠️  작업이 중단되었습니다!")
        print(f"🔄 다음에 이어서 할 수 있습니다.")
    else:
        print(f"🎉 배치 폴더 섞기 완료!")
    
    print(f"⏰ {'중단' if was_interrupted else '완료'} 시간: {end_time}")
    print(f"⏱️  소요 시간: {total_elapsed:.2f}초")
    print(f"✅ 성공: {success_count}개")
    if error_count > 0:
        print(f"❌ 실패: {error_count}개")
    
    return shuffled_folder, was_interrupted

def manage_incomplete_folders(root_folder):
    """미완성 폴더 관리"""
    manager = ShuffleManager(root_folder)
    incomplete_folders = manager.find_incomplete_folders()
    
    if not incomplete_folders:
        print("✅ 미완성된 섞기 폴더가 없습니다.")
        return
    
    print(f"📋 미완성된 섞기 폴더: {len(incomplete_folders)}개")
    print("=" * 50)
    
    for i, (folder_path, progress) in enumerate(incomplete_folders, 1):
        folder_name = os.path.basename(folder_path)
        completed = progress.get('completed_index', 0)
        total = progress.get('total_count', 0)
        progress_percent = (completed / total * 100) if total > 0 else 0
        
        print(f"{i}. 📁 {folder_name}")
        print(f"   진행률: {completed}/{total} ({progress_percent:.1f}%)")
        print(f"   중단 시간: {progress.get('timestamp', 'Unknown')}")
    
    print("\n작업을 선택하세요:")
    print("1. 특정 폴더 이어서 하기")
    print("2. 모든 미완성 폴더 삭제")
    print("3. 특정 폴더만 삭제")
    print("4. 아무것도 하지 않기")
    
    choice = input("선택 (1-4): ").strip()
    
    if choice == '1':
        if len(incomplete_folders) == 1:
            folder_path = incomplete_folders[0][0]
        else:
            folder_num = input(f"이어서 할 폴더 번호 (1-{len(incomplete_folders)}): ").strip()
            try:
                folder_path = incomplete_folders[int(folder_num) - 1][0]
            except:
                print("❌ 잘못된 번호입니다.")
                return
        
        print(f"🔄 이어서 하기: {os.path.basename(folder_path)}")
        return shuffle_and_create_new_folder(root_folder, "", resume_folder=folder_path)
        
    elif choice == '2':
        print("🗑️  모든 미완성 폴더를 삭제합니다...")
        for folder_path, _ in incomplete_folders:
            manager.clean_incomplete_folder(folder_path)
            
    elif choice == '3':
        folder_num = input(f"삭제할 폴더 번호 (1-{len(incomplete_folders)}): ").strip()
        try:
            folder_path = incomplete_folders[int(folder_num) - 1][0]
            manager.clean_incomplete_folder(folder_path)
        except:
            print("❌ 잘못된 번호입니다.")
            
    elif choice == '4':
        print("👍 아무것도 하지 않습니다.")
    else:
        print("❌ 잘못된 선택입니다.")

def main():
    """메인 실행 함수"""
    print("🎲 배치 폴더 이미지 섞기 도구 (중단/재시작 지원)")
    print("   원본 배치 폴더는 그대로 유지하고")
    print("   섞인 이미지들은 새 폴더에 복사합니다")
    print("   Ctrl+C로 중단하고 나중에 이어서 할 수 있습니다")
    print("=" * 60)
    
    # 사용자 입력
    root_folder = input("📁 루트 폴더 경로: ").strip().strip('"')
    
    if not root_folder:
        print("❌ 폴더 경로를 입력해주세요.")
        return
    elif not os.path.exists(root_folder):
        print(f"❌ 폴더 '{root_folder}'가 존재하지 않습니다.")
        return
    
    print("\n작업을 선택하세요:")
    print("1. 새로 섞기 시작")
    print("2. 미완성 작업 관리")
    
    choice = input("선택 (1 또는 2): ").strip()
    
    if choice == '1':
        # 미완성 폴더가 있는지 먼저 확인
        manager = ShuffleManager(root_folder)
        incomplete_folders = manager.find_incomplete_folders()
        
        if incomplete_folders:
            print(f"\n⚠️  미완성된 섞기 작업이 {len(incomplete_folders)}개 있습니다:")
            for i, (folder_path, progress) in enumerate(incomplete_folders, 1):
                folder_name = os.path.basename(folder_path)
                completed = progress.get('completed_index', 0)
                total = progress.get('total_count', 0)
                progress_percent = (completed / total * 100) if total > 0 else 0
                print(f"  {i}. {folder_name} ({progress_percent:.1f}% 완료)")
            
            print("\n새로 시작할 때 기존 미완성 폴더를 어떻게 할까요?")
            print("1. 모든 미완성 폴더 삭제 후 새로 시작")
            print("2. 미완성 폴더 유지하고 새 폴더 추가 생성")
            print("3. 취소 (미완성 작업 관리로 가기)")
            
            cleanup_choice = input("선택 (1-3): ").strip()
            
            if cleanup_choice == '1':
                print("🗑️  모든 미완성 폴더를 삭제합니다...")
                for folder_path, _ in incomplete_folders:
                    manager.clean_incomplete_folder(folder_path)
                print("✅ 정리 완료! 이제 새로 시작합니다.")
            elif cleanup_choice == '2':
                print("📁 기존 폴더를 유지하고 새 폴더를 추가로 생성합니다.")
            elif cleanup_choice == '3':
                print("👈 미완성 작업 관리로 이동하세요.")
                return
            else:
                print("❌ 잘못된 선택입니다.")
                return
        
        new_name = input("\n📝 새 파일명 접두사: ").strip()
        if not new_name:
            print("❌ 파일명 접두사를 입력해주세요.")
            return
        
        # 고급 옵션
        print("\n고급 옵션:")
        seed_input = input("🎯 랜덤 시드 (비워두면 완전 랜덤): ").strip()
        seed = int(seed_input) if seed_input.isdigit() else None
        
        folder_suffix = input("📁 새 폴더 접미사 (기본값: shuffled): ").strip()
        if not folder_suffix:
            folder_suffix = "shuffled"
        
        print(f"\n💡 Ctrl+C로 중단하고 나중에 이어서 할 수 있습니다!")
        
        confirm = input("시작하시겠습니까? (y/n): ").strip().lower()
        if confirm == 'y':
            try:
                result_folder, was_interrupted = shuffle_and_create_new_folder(
                    root_folder, new_name, seed, folder_suffix
                )
                if result_folder:
                    if was_interrupted:
                        print(f"\n⚠️  중단됨: {os.path.basename(result_folder)}")
                        print("💡 다음에 '미완성 작업 관리'에서 이어서 하세요!")
                    else:
                        print(f"\n🎉 완료! 새 폴더: {os.path.basename(result_folder)}")
            except KeyboardInterrupt:
                print(f"\n⚠️  사용자가 중단했습니다.")
        else:
            print("❌ 작업이 취소되었습니다.")
            
    elif choice == '2':
        manage_incomplete_folders(root_folder)
    else:
        print("❌ 잘못된 선택입니다.")

# 사용 예시
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n⚠️  프로그램이 중단되었습니다.")
    except Exception as e:
        print(f"\n❌ 예상치 못한 오류: {e}")
    finally:
        input("\n⏸️  엔터를 누르면 종료됩니다...")

