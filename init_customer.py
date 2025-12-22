#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
デフォルト顧客とテストカードを作成するスクリプト

このスクリプトは、テスト環境用のデフォルト顧客を作成し、
テストカードを登録します。顧客IDは.envファイルに保存されます。
"""

import os
import payjp
import requests
from dotenv import load_dotenv

# .envファイルから環境変数を読み込み
load_dotenv()

SECRET_KEY = os.environ.get('SECRET_KEY')
if not SECRET_KEY:
    print("エラー: SECRET_KEYが設定されていません。")
    print(".envファイルにSECRET_KEYを設定してください。")
    exit(1)

payjp.api_key = SECRET_KEY

# テストカード情報を環境変数から読み込み
CARD_INFO_JSON = os.environ.get('CARD_INFO')
if not CARD_INFO_JSON:
    print("エラー: CARD_INFOが設定されていません。")
    print(".envファイルにCARD_INFOを設定してください。")
    print("\n.env.exampleを参照してください。")
    exit(1)

try:
    import json
    TEST_CARDS = json.loads(CARD_INFO_JSON)
    print(f"✓ カード情報を読み込みました: {len(TEST_CARDS)}枚")
except json.JSONDecodeError as e:
    print(f"エラー: CARD_INFOのJSON形式が不正です: {e}")
    exit(1)

def create_card_token(card_info):
    """カードトークンを作成（requestsライブラリを使用）"""
    print(f"{card_info['brand']}カードのトークンを作成中...")
    try:
        # requestsライブラリを使用して直接APIを呼び出し
        url = 'https://api.pay.jp/v1/tokens'
        headers = {
            'X-Payjp-Direct-Token-Generate': 'true'
        }
        auth = (SECRET_KEY, '')  # Basic認証（ユーザー名がAPIキー、パスワードは空）
        data = {
            'card[number]': card_info['number'],
            'card[exp_month]': card_info['exp_month'],
            'card[exp_year]': card_info['exp_year'],
            'card[cvc]': card_info['cvc'],
            'card[name]': card_info['name']
        }
        
        response = requests.post(url, headers=headers, auth=auth, data=data)
        response.raise_for_status()
        
        token_data = response.json()
        token_id = token_data['id']
        print(f"✓ {card_info['brand']}トークン作成成功: {token_id}")
        return token_id
    except requests.exceptions.HTTPError as e:
        print(f"✗ {card_info['brand']}トークン作成失敗: {e}")
        if e.response:
            print(f"  エラー詳細: {e.response.text}")
        return None
    except Exception as e:
        print(f"✗ {card_info['brand']}トークン作成失敗: {e}")
        return None


def create_default_customer(token_id):
    """デフォルト顧客を作成"""
    print("\nデフォルト顧客を作成中...")
    try:
        customer = payjp.Customer.create(
            email='demo@payjp-flask-chatbot.example.com',
            description='チャットボットデモ用デフォルト顧客',
            card=token_id
        )
        print(f"✓ 顧客作成成功: {customer.id}")
        print(f"  メール: {customer.email}")
        print(f"  説明: {customer.description}")
        
        # 登録されたカード情報を表示
        if customer.default_card:
            card = customer.cards.data[0]
            print(f"\n✓ カード登録成功:")
            print(f"  ブランド: {card.brand}")
            print(f"  下4桁: {card.last4}")
            print(f"  有効期限: {card.exp_month}/{card.exp_year}")
            print(f"  名義: {card.name}")
        return customer.id
    except Exception as e:
        print(f"✗ 顧客作成失敗: {e}")
        return None

def add_card_to_customer(customer_id, token_id, card_brand):
    """顧客にカードを追加"""
    print(f"\n{card_brand}カードを顧客に追加中...")
    try:
        customer = payjp.Customer.retrieve(customer_id)
        card = customer.cards.create(card=token_id)
        print(f"✓ {card_brand}カード追加成功")
        print(f"  カードID: {card.id}")
        print(f"  ブランド: {card.brand}")
        print(f"  下4桁: {card.last4}")
        return card.id
    except Exception as e:
        print(f"✗ {card_brand}カード追加失敗: {e}")
        return None

def display_customer_cards(customer_id):
    """顧客の全カード情報を表示"""
    print("\n登録済みカード一覧:")
    try:
        customer = payjp.Customer.retrieve(customer_id)
        for i, card in enumerate(customer.cards.data, 1):
            # TEST_CARDSから詳細情報を取得
            card_details = TEST_CARDS[i-1] if i <= len(TEST_CARDS) else {}
            
            print(f"\n  カード{i}:")
            print(f"    ID: {card_details.get('id', 'N/A')}")
            print(f"    PAY.JP Card ID: {card.id}")
            print(f"    ブランド: {card.brand}")
            print(f"    下4桁: {card.last4}")
            print(f"    有効期限: {card.exp_month}/{card.exp_year}")
            print(f"    名義: {card.name}")
            print(f"    発行会社: {card_details.get('issuer', 'N/A')}")
            print(f"    特徴: {card_details.get('feature', 'N/A')}")
            if card.id == customer.default_card:
                print(f"    ★ デフォルトカード")
    except Exception as e:
        print(f"✗ カード情報の取得に失敗: {e}")

def update_env_file(customer_id):
    """顧客IDを.envファイルに追加"""
    print(f"\n.envファイルを更新中...")
    
    env_path = '.env'
    
    # 既存の.envファイルを読み込み
    env_lines = []
    customer_id_exists = False
    
    if os.path.exists(env_path):
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                if line.startswith('DEFAULT_CUSTOMER_ID='):
                    env_lines.append(f'DEFAULT_CUSTOMER_ID={customer_id}\n')
                    customer_id_exists = True
                else:
                    env_lines.append(line)
    
    # DEFAULT_CUSTOMER_IDが存在しない場合は追加
    if not customer_id_exists:
        env_lines.append(f'DEFAULT_CUSTOMER_ID={customer_id}\n')
    
    # .envファイルに書き込み
    with open(env_path, 'w', encoding='utf-8') as f:
        f.writelines(env_lines)
    
    print(f"✓ .envファイル更新成功")
    print(f"  DEFAULT_CUSTOMER_ID={customer_id}")

def clear_session_data():
    """セッションデータ（カートと購入履歴）をクリア"""
    print("\n" + "=" * 60)
    print("セッションデータのクリア")
    print("=" * 60)
    
    session_dir = 'flask_session'
    
    if os.path.exists(session_dir):
        import shutil
        try:
            shutil.rmtree(session_dir)
            print(f"✓ {session_dir} ディレクトリを削除しました")
            print("✓ カートと購入履歴がクリアされました")
        except PermissionError:
            print(f"✗ セッションディレクトリの削除に失敗: アクセス権限エラー")
            print(f"  → app.pyが実行中の可能性があります。アプリケーションを停止してから再実行してください。")
            return False
        except Exception as e:
            print(f"✗ セッションディレクトリの削除に失敗: {e}")
            return False
    else:
        print(f"✓ {session_dir} ディレクトリは存在しません（クリア済み）")
    
    print("\n【重要】セッションを完全にクリアするには:")
    print("1. app.pyを停止してください（実行中の場合）")
    print("2. このスクリプトを実行してください")
    print("3. ブラウザのクッキーをクリアしてください、または")
    print("   シークレットモード/プライベートブラウジングで開き直してください")
    print("4. app.pyを再起動してください")
    
    return True

def main():
    print("=" * 60)
    print("PAY.JP デフォルト顧客セットアップ（複数カード対応）")
    print("=" * 60)
    
    # メニュー表示
    print("\n選択してください:")
    print("1. 顧客とカードのセットアップ")
    print("2. セッションデータのクリア（カートと購入履歴）")
    print("3. 両方実行")
    
    choice = input("\n選択 (1/2/3): ").strip()
    
    if choice == '2':
        clear_session_data()
        return
    elif choice == '3':
        clear_session_data()
        print("\n")
    
    # 既存の顧客IDをチェック
    existing_customer_id = os.environ.get('DEFAULT_CUSTOMER_ID')
    if existing_customer_id:
        print(f"\n既存の顧客ID: {existing_customer_id}")
        response = input("既存の顧客を削除して新しい顧客を作成しますか? (y/N): ")
        if response.lower() != 'y':
            print("\nセットアップをキャンセルしました。")
            return
        
        # 既存の顧客を削除
        try:
            print(f"\n既存の顧客を削除中: {existing_customer_id}")
            customer = payjp.Customer.retrieve(existing_customer_id)
            customer.delete()
            print("✓ 既存の顧客を削除しました")
        except Exception as e:
            print(f"✗ 既存の顧客の削除に失敗: {e}")
    
    # 全カードのトークンを作成
    print(f"\n{len(TEST_CARDS)}枚のカードトークンを作成します...")
    tokens = []
    for card_info in TEST_CARDS:
        token_id = create_card_token(card_info)
        if not token_id:
            print(f"\nセットアップ失敗: {card_info['brand']}トークンを作成できませんでした")
            return
        tokens.append({'token_id': token_id, 'brand': card_info['brand']})
    
    # デフォルト顧客を作成（最初のカードで）
    customer_id = create_default_customer(tokens[0]['token_id'])
    if not customer_id:
        print("\nセットアップ失敗: 顧客を作成できませんでした")
        return
    
    # 残りのカードを追加
    for token_info in tokens[1:]:
        add_card_to_customer(customer_id, token_info['token_id'], token_info['brand'])
    
    # 全カード情報を表示
    display_customer_cards(customer_id)
    
    # .envファイルを更新
    update_env_file(customer_id)
    
    print("\n" + "=" * 60)
    print("✓ セットアップ完了!")
    print("=" * 60)
    print(f"\n登録されたカード: {len(TEST_CARDS)}枚")
    print("  1. Visa (4242...)")
    print("  2. Mastercard (5555...)")
    print("  3. JCB (3530...)")
    print("\n次のステップ:")
    print("1. アプリケーションを起動: python app.py")
    print("2. ブラウザで http://localhost:5000/ にアクセス")
    print("3. カードを選択して決済をテスト")
    print()

if __name__ == '__main__':
    main()
