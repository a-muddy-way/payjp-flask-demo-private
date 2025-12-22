import os
import json
from flask import Flask, render_template, request, jsonify, session
from datetime import timedelta
import payjp
from dotenv import load_dotenv
import google.generativeai as genai

# .envファイルから環境変数を読み込み
load_dotenv()

SECRET_KEY = os.environ.get('SECRET_KEY')
PUBLIC_KEY = os.environ.get('PUBLIC_KEY')
DEFAULT_CUSTOMER_ID = os.environ.get('DEFAULT_CUSTOMER_ID')
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')

payjp.api_key = SECRET_KEY

# カード情報を環境変数から読み込み
CARD_INFO_JSON = os.environ.get('CARD_INFO')
CARD_INFO = []
if CARD_INFO_JSON:
    try:
        CARD_INFO = json.loads(CARD_INFO_JSON)
        print(f"✓ カード情報を読み込みました: {len(CARD_INFO)}枚")
    except json.JSONDecodeError as e:
        print(f"警告: CARD_INFOのJSON形式が不正です: {e}")
else:
    print("警告: CARD_INFOが設定されていません。カード推薦機能は無効です。")

# Gemini APIの設定
gemini_model = None
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
    gemini_model = genai.GenerativeModel('gemini-2.5-flash-lite')
    print("✓ Gemini APIが初期化されました")
else:
    print("警告: GEMINI_API_KEYが設定されていません。チャット機能はルールベースで動作します。")

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY_FLASK', 'dev-secret-key-change-in-production')
app.config['SESSION_TYPE'] = 'filesystem'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=24)

# デフォルト顧客情報をキャッシュ
default_customer = None

def load_default_customer():
    """デフォルト顧客情報を読み込み"""
    global default_customer
    
    if not DEFAULT_CUSTOMER_ID:
        print("警告: DEFAULT_CUSTOMER_IDが設定されていません")
        print("初期セットアップを実行してください: python init_customer.py")
        return
    
    try:
        default_customer = payjp.Customer.retrieve(DEFAULT_CUSTOMER_ID)
        if default_customer.default_card and len(default_customer.cards.data) > 0:
            print(f"✓ デフォルト顧客を読み込みました: {default_customer.id}")
            print(f"  登録済みカード数: {len(default_customer.cards.data)}枚")
        else:
            print(f"警告: 顧客 {DEFAULT_CUSTOMER_ID} にカードが登録されていません")
    except Exception as e:
        print(f"エラー: デフォルト顧客の読み込みに失敗: {e}")
        print("初期セットアップを実行してください: python init_customer.py")

# アプリケーション起動時にデフォルト顧客を読み込み
load_default_customer()

def recommend_card(cart_total):
    """カート合計に基づいて最適なカードを推薦"""
    if not CARD_INFO or not default_customer:
        return None
    
    # 顧客の全カードを取得
    try:
        customer = payjp.Customer.retrieve(default_customer.id)
        customer_cards = {card.id: card for card in customer.cards.data}
    except Exception as e:
        print(f"カード情報の取得に失敗: {e}")
        return None
    
    # カード情報とPAY.JPカードIDをマッピング
    # CARD_INFOのインデックスとcustomer.cards.dataのインデックスが対応していると仮定
    card_recommendations = []
    
    for i, card_info in enumerate(CARD_INFO):
        if i < len(customer.cards.data):
            payjp_card = customer.cards.data[i]
            
            # 条件達成可能かチェック
            condition_achievable = False
            if card_info.get('condition_type') == 'threshold':
                condition_amount = card_info.get('condition_amount', 0)
                if cart_total >= condition_amount:
                    condition_achievable = True
            
            card_recommendations.append({
                'card_id': payjp_card.id,
                'card_info': card_info,
                'condition_achievable': condition_achievable,
                'reward_rate': card_info.get('reward_rate', 0)
            })
    
    # 推薦ロジック: 条件達成可能なカードを優先、次に還元率でソート
    card_recommendations.sort(key=lambda x: (not x['condition_achievable'], -x['reward_rate']))
    
    if card_recommendations:
        recommended = card_recommendations[0]
        return {
            'card_id': recommended['card_id'],
            'brand': recommended['card_info']['brand'],
            'issuer': recommended['card_info']['issuer'],
            'feature': recommended['card_info']['feature'],
            'reward_rate': recommended['reward_rate'],
            'condition_achievable': recommended['condition_achievable'],
            'reason': 'この条件を達成できます！' if recommended['condition_achievable'] else f"還元率{recommended['reward_rate']}%で最もお得です"
        }
    
    return None

# 書籍ダミーデータ
BOOKS = [
    {
        'id': 1,
        'title': 'Python実践入門',
        'author': '山田太郎',
        'price': 3200,
        'description': 'Pythonの基礎から実践的な開発まで学べる一冊',
        'image': 'https://via.placeholder.com/150/4A90E2/ffffff?text=Python'
    },
    {
        'id': 2,
        'title': 'Web開発の教科書',
        'author': '佐藤花子',
        'price': 2800,
        'description': 'HTML、CSS、JavaScriptの基本をマスター',
        'image': 'https://via.placeholder.com/150/50C878/ffffff?text=Web'
    },
    {
        'id': 3,
        'title': 'データベース設計入門',
        'author': '鈴木一郎',
        'price': 3500,
        'description': 'SQLとデータベース設計の基礎を学ぶ',
        'image': 'https://via.placeholder.com/150/E74C3C/ffffff?text=Database'
    },
    {
        'id': 4,
        'title': 'AI・機械学習の基礎',
        'author': '田中美咲',
        'price': 4200,
        'description': '機械学習とディープラーニングの入門書',
        'image': 'https://via.placeholder.com/150/9B59B6/ffffff?text=AI'
    },
    {
        'id': 5,
        'title': 'クラウド技術完全ガイド',
        'author': '伊藤健太',
        'price': 3800,
        'description': 'AWS、Azure、GCPの基礎から応用まで',
        'image': 'https://via.placeholder.com/150/F39C12/ffffff?text=Cloud'
    }
]


@app.route('/')
@app.route('/chat')
def index():
    # セッションの初期化
    if 'cart' not in session:
        session['cart'] = []
    if 'purchase_history' not in session:
        session['purchase_history'] = []
    if 'selected_card_id' not in session and default_customer and default_customer.default_card:
        session['selected_card_id'] = default_customer.default_card
    
    # 全カード情報を取得
    cards_info = []
    if default_customer:
        try:
            customer = payjp.Customer.retrieve(default_customer.id)
            for i, card in enumerate(customer.cards.data):
                # CARD_INFOから対応する情報を取得
                card_details = CARD_INFO[i] if i < len(CARD_INFO) else {}
                
                cards_info.append({
                    'id': card.id,
                    'brand': card.brand,
                    'last4': card.last4,
                    'exp_month': card.exp_month,
                    'exp_year': card.exp_year,
                    'name': card.name,
                    'is_default': card.id == customer.default_card,
                    'issuer': card_details.get('issuer', ''),
                    'feature': card_details.get('feature', '')
                })
        except Exception as e:
            print(f"カード情報の取得に失敗: {e}")
    
    return render_template('index.html', public_key=PUBLIC_KEY, cards_info=cards_info, selected_card_id=session.get('selected_card_id'))



@app.route('/api/books', methods=['GET'])
def get_books():
    """書籍一覧を取得"""
    return jsonify({'books': BOOKS})


@app.route('/api/chat', methods=['POST'])
def chat_message():
    """チャットメッセージを処理"""
    data = request.json
    user_message = data.get('message', '')
    
    # Gemini APIが利用可能な場合はLLMを使用
    if gemini_model:
        try:
            # Function定義
            show_books_function = {
                "name": "show_books",
                "description": "ユーザーが書籍の紹介、一覧表示、または特定の本を探している時に呼び出す関数。例:「書籍を紹介して」「本を見せて」「一覧を表示」「Pythonの本はありますか」など。この関数を呼び出すと、画面に書籍リストが表示されます。",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "reason": {
                            "type": "string",
                            "description": "書籍リストを表示する理由やユーザーの要求内容"
                        }
                    },
                    "required": ["reason"]
                }
            }
            
            # 書籍カタログ情報をコンテキストとして準備
            books_context = "\n".join([
                f"- {book['title']} (著者: {book['author']}, 価格: ¥{book['price']:,}, ID: {book['id']})\n  説明: {book['description']}"
                for book in BOOKS
            ])
            
            # システムプロンプト
            system_prompt = f"""あなたは書籍検索サイトに詳しい、ユーザを補助する優秀なアシスタントです。
以下の書籍カタログから、ユーザーの質問に答えてください。

【書籍カタログ】
{books_context}

【重要な指示】
以下の場合、必ずshow_books関数を呼び出してください：
1. ユーザーが「書籍」「本」「紹介」「一覧」「見せて」などのキーワードを使った場合
2. ユーザーが特定のジャンルやトピックの本を探している場合（例：「Pythonの本は？」）
3. ユーザーが「どんな本がありますか？」などと質問した場合

※まずshow_books関数を呼び出してから、回答を行ってしてください。

【役割】
- カートに追加したい場合は、右側の書籍カードにある「カートに追加」ボタンをクリックするよう案内してください
- 価格や著者などの情報は不要です。対象のtitleとdescriptionを伝えてください
- フレンドリーで親切な対応を心がけてください
- マークダウン形式を使わず、シンプルなテキストで回答してください

【注意事項】
- 書籍カタログに載っていない本については、「申し訳ございませんが、その本は現在取り扱っておりません」と伝えてください
- カートへの追加や決済は、ユーザー自身が画面上のボタンで行う必要があります
"""
            
            # Gemini APIを呼び出し（Function Calling対応）
            response = gemini_model.generate_content(
                system_prompt + "\n\nユーザー: " + user_message,
                tools=[{"function_declarations": [show_books_function]}]
            )
            
            # Function Callがあるかチェック
            show_books_flag = False
            final_response_text = ""
            
            print(f"\n=== Gemini API Response Debug ===")
            print(f"Candidates: {len(response.candidates)}")
            if response.candidates:
                print(f"Parts: {len(response.candidates[0].content.parts)}")
            
            if response.candidates[0].content.parts:
                for i, part in enumerate(response.candidates[0].content.parts):
                    print(f"\nPart {i}:")
                    print(f"  Type: {type(part)}")
                    print(f"  Has function_call: {hasattr(part, 'function_call')}")
                    print(f"  Has text: {hasattr(part, 'text')}")
                    
                    # Function Callの場合
                    if hasattr(part, 'function_call') and part.function_call:
                        print(f"  Function name: {part.function_call.name}")
                        print(f"  Function args: {part.function_call.args}")
                        
                        if part.function_call.name == "show_books":
                            show_books_flag = True
                            print(f"\n✓✓✓ show_books関数が呼び出されました! ✓✓✓")
                            
                            # Function Callの結果を返して再度LLMを呼び出し
                            function_response = {
                                "name": "show_books",
                                "response": {"status": "success", "message": "書籍リストを表示しました"}
                            }
                            
                            # 2回目の呼び出し
                            second_response = gemini_model.generate_content([
                                {"role": "user", "parts": [{"text": system_prompt + "\n\nユーザー: " + user_message}]},
                                {"role": "model", "parts": [part]},
                                {"role": "user", "parts": [{"function_response": function_response}]}
                            ])
                            
                            final_response_text = second_response.text
                    
                    # テキストレスポンスの場合
                    elif hasattr(part, 'text') and part.text:
                        final_response_text = part.text
            
            # レスポンスがない場合のフォールバック
            if not final_response_text:
                final_response_text = response.text if hasattr(response, 'text') else "申し訳ございません。応答を生成できませんでした。"
            
            return jsonify({
                'response': final_response_text,
                'show_books': show_books_flag
            })
            
        except Exception as e:
            print(f"Gemini APIエラー: {e}")
            import traceback
            print(traceback.format_exc())
            # エラー時はルールベースにフォールバック
            return jsonify({
                'response': '申し訳ございません。現在チャット機能に問題が発生しています。「ヘルプ」と入力すると基本的な使い方が表示されます。',
                'show_books': False
            })
    
    # Gemini APIが利用できない場合はルールベースで応答
    user_message_lower = user_message.lower()
    
    if 'こんにちは' in user_message or 'hello' in user_message_lower:
        response = 'こんにちは!書籍カタログへようこそ。右側の書籍リストから気になる本を選んでカートに追加してください。'
    elif 'ヘルプ' in user_message or 'help' in user_message_lower:
        response = '''使い方:
1. 右側の書籍リストから気になる本を探す
2. 「カートに追加」ボタンをクリック
3. 右側のカートで内容を確認
4. 「決済する」ボタンでお支払い

※より詳しい質問に答えるには、GEMINI_API_KEYを設定してください。'''
    else:
        response = 'ご質問ありがとうございます。書籍の購入についてお手伝いします。「ヘルプ」と入力すると使い方が表示されます。\n\n※より詳しい質問に答えるには、GEMINI_API_KEYを設定してください。'
    
    return jsonify({
        'response': response,
        'show_books': False
    })


@app.route('/api/cart/add', methods=['POST'])
def add_to_cart():
    """カートに書籍を追加"""
    data = request.json
    book_id = data.get('book_id')
    
    # 書籍を検索
    book = next((b for b in BOOKS if b['id'] == book_id), None)
    if not book:
        return jsonify({'error': '書籍が見つかりません'}), 404
    
    # カートに追加
    if 'cart' not in session:
        session['cart'] = []
    
    # 既にカートにある場合は数量を増やす
    cart_item = next((item for item in session['cart'] if item['id'] == book_id), None)
    if cart_item:
        cart_item['quantity'] += 1
    else:
        session['cart'].append({
            'id': book['id'],
            'title': book['title'],
            'price': book['price'],
            'quantity': 1
        })
    
    session.modified = True
    
    # カート合計を計算
    cart_total = sum(item['price'] * item['quantity'] for item in session['cart'])
    
    # カード推薦を取得
    recommended_card = recommend_card(cart_total)
    
    return jsonify({
        'success': True,
        'cart': session['cart'],
        'cart_total': cart_total,
        'recommended_card': recommended_card
    })


@app.route('/api/cart/remove', methods=['POST'])
def remove_from_cart():
    """カートから書籍を削除"""
    data = request.json
    book_id = data.get('book_id')
    
    if 'cart' in session:
        session['cart'] = [item for item in session['cart'] if item['id'] != book_id]
        session.modified = True
    
    return jsonify({'success': True, 'cart': session.get('cart', [])})


@app.route('/api/cart/update', methods=['POST'])
def update_cart():
    """カート内の数量を更新"""
    data = request.json
    book_id = data.get('book_id')
    quantity = data.get('quantity', 1)
    
    if 'cart' in session:
        cart_item = next((item for item in session['cart'] if item['id'] == book_id), None)
        if cart_item:
            if quantity <= 0:
                session['cart'] = [item for item in session['cart'] if item['id'] != book_id]
            else:
                cart_item['quantity'] = quantity
            session.modified = True
    
    return jsonify({'success': True, 'cart': session.get('cart', [])})


@app.route('/api/cart/get', methods=['GET'])
def get_cart():
    """カートの内容を取得"""
    return jsonify({'cart': session.get('cart', [])})


@app.route('/pay', methods=['POST'])
def pay():
    """Ajax決済API"""
    # カートの合計金額を計算
    cart = session.get('cart', [])
    amount = sum(item['price'] * item['quantity'] for item in cart)
    
    if amount == 0:
        return jsonify({'success': False, 'error': 'カートが空です'}), 400
    
    # デフォルト顧客が設定されていない場合はエラー
    if not default_customer:
        return jsonify({'success': False, 'error': '顧客情報が設定されていません'}), 400
    
    try:
        # 選択されたカードで決済
        selected_card_id = session.get('selected_card_id')
        
        charge_params = {
            'amount': amount,
            'currency': 'jpy',
            'customer': default_customer.id,
            'description': '書籍購入 - チャットボットデモ'
        }
        
        # 選択されたカードがあれば指定
        if selected_card_id:
            charge_params['card'] = selected_card_id
        
        charge = payjp.Charge.create(**charge_params)
        
        # 購入履歴に追加
        from datetime import datetime
        purchase = {
            'id': charge.id,
            'items': cart.copy(),
            'total': amount,
            'timestamp': charge.created,
            'date': datetime.fromtimestamp(charge.created).strftime('%Y-%m-%d %H:%M:%S')
        }
        
        if 'purchase_history' not in session:
            session['purchase_history'] = []
        session['purchase_history'].insert(0, purchase)  # 最新を先頭に
        
        # カートをクリア
        session['cart'] = []
        session.modified = True
        
        return jsonify({
            'success': True,
            'charge_id': charge.id,
            'amount': amount,
            'purchase': purchase
        })
    except Exception as e:
        print(f"決済エラー: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/select-card', methods=['POST'])
def select_card():
    """カードを選択"""
    data = request.json
    card_id = data.get('card_id')
    
    if not card_id:
        return jsonify({'success': False, 'error': 'カードIDが指定されていません'}), 400
    
    # セッションに保存
    session['selected_card_id'] = card_id
    session.modified = True
    
    # カート合計を計算
    cart = session.get('cart', [])
    cart_total = sum(item['price'] * item['quantity'] for item in cart)
    
    # カード推薦を取得
    recommended_card = recommend_card(cart_total)
    
    return jsonify({
        'success': True,
        'selected_card_id': card_id,
        'cart_total': cart_total,
        'recommended_card': recommended_card
    })


@app.route('/api/purchase-history', methods=['GET'])
def get_purchase_history():
    """購入履歴を取得"""
    return jsonify({'history': session.get('purchase_history', [])})


if __name__ == '__main__':
    app.run(debug=True)
