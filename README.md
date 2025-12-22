# PAY.JP Flask チャットボットデモ

**Gemini AI × PAY.JP** を活用した、インテリジェントな書籍購入デモアプリケーションです。  
チャットボットと対話しながら書籍を探し、最適なクレジットカードで決済できます。

## ✨ 主な機能

### 🤖 AIチャットアシスタント
- **Gemini 2.5 Flash Lite**を使用した自然な対話
- Function Callingによる書籍リスト表示の自動制御
- 書籍に関する質問への回答

### 📚 書籍カタログ
- 5冊のダミー書籍データ（Python、Web開発、データベース、AI、クラウド）
- カート機能による複数書籍の購入
- リアルタイムな合計金額計算

### 💳 スマートカード推薦
- **カート内容に基づく最適カードの自動推薦**
- 複数のクレジットカードから選択可能
- 条件達成可能なカードを優先的に推薦
- 還元率による自動ソート

### � PAY.JP決済
- 顧客登録済みカードによる決済
- 購入履歴の自動記録

## 🚀 セットアップ

### 前提条件
- Python 3.8以上
- PAY.JPアカウント（テストモードでの実行を想定）
- Google Gemini APIキー（オプション）

### 1. リポジトリのクローン

```bash
git clone <repository-url>
cd payjp-flask-demo-private
```

### 2. 仮想環境の作成とアクティベート

```bash
# 仮想環境を作成
python -m venv venv

# 仮想環境をアクティベート（Windows）
venv\Scripts\activate

# 仮想環境をアクティベート（Mac/Linux）
source venv/bin/activate
```

### 3. 依存関係のインストール

```bash
pip install -r requirements.txt
```

### 4. 環境変数の設定

`.env`ファイルを作成し、以下の内容を設定してください:

```env
# PAY.JP APIキー
PUBLIC_KEY=pk_test_xxxxxxxxxxxxxxxx
SECRET_KEY=sk_test_xxxxxxxxxxxxxxxx

# Flask セッション用シークレットキー
SECRET_KEY_FLASK=your-secret-key-change-in-production

# Google Gemini APIキー（オプション）
GEMINI_API_KEY=your-gemini-api-key

# デフォルト顧客ID（初期セットアップ後に自動設定）
DEFAULT_CUSTOMER_ID=

# カード情報（JSON形式）
CARD_INFO=[
  {
    "id": "visa_card",
    "brand": "Visa",
    "issuer": "三井住友カード",
    "number": "4242424242424242",
    "exp_month": "12",
    "exp_year": "2030",
    "cvc": "123",
    "name": "TARO YAMADA",
    "feature": "基本還元率1.0%",
    "reward_rate": 1.0,
    "condition_type": "none"
  },
  {
    "id": "mastercard",
    "brand": "Mastercard",
    "issuer": "楽天カード",
    "number": "5555555555554444",
    "exp_month": "12",
    "exp_year": "2030",
    "cvc": "123",
    "name": "TARO YAMADA",
    "feature": "5,000円以上で2.0%還元",
    "reward_rate": 2.0,
    "condition_type": "threshold",
    "condition_amount": 5000
  },
  {
    "id": "jcb_card",
    "brand": "JCB",
    "issuer": "JCBカード",
    "number": "3530111333300000",
    "exp_month": "12",
    "exp_year": "2030",
    "cvc": "123",
    "name": "TARO YAMADA",
    "feature": "基本還元率1.5%",
    "reward_rate": 1.5,
    "condition_type": "none"
  }
]
```

> [!IMPORTANT]
> `.env`ファイルは`.gitignore`に含まれており、Gitにコミットされません。

### 5. 初期セットアップ（顧客とカードの登録）

```bash
python init_customer.py
```

メニューから以下を選択:
- **1**: 顧客とカードのセットアップ（初回）
- **2**: セッションデータのクリア（カートと購入履歴）
- **3**: 両方実行

初回は**1**または**3**を選択してください。

> [!NOTE]
> このスクリプトは、PAY.JPにテスト顧客を作成し、複数のテストカードを登録します。
> 顧客IDは自動的に`.env`ファイルに保存されます。

## 📖 使い方

### アプリケーションの起動

```bash
python app.py
```

ブラウザで http://localhost:5000/ にアクセスしてください。

### 基本的な操作フロー

1. **チャットで書籍を探す**
   - 「書籍を紹介して」「Pythonの本はありますか?」などと入力
   - Gemini AIが自動的に書籍リストを表示

2. **カートに追加**
   - 中央の書籍カードから「カートに追加」ボタンをクリック
   - 右側のカートに追加されます

3. **カード推薦を確認**
   - カートに商品を追加すると、最適なカードが自動推薦されます
   - 💡アイコン付きのメッセージで通知されます

4. **カードを選択**
   - 右側のカートセクションでクレジットカードを選択
   - 推薦カードは金色でハイライト表示されます

5. **決済**
   - 「決済する」ボタンをクリック
   - 決済完了後、購入履歴に記録されます

## 🎯 カード推薦ロジック

アプリケーションは以下のロジックで最適なカードを推薦します:

1. **条件達成可能なカードを優先**
   - 例: 「5,000円以上で2.0%還元」のカードは、カート合計が5,000円以上の場合に推薦

2. **還元率でソート**
   - 条件が同じ場合、還元率が高いカードを優先

3. **リアルタイム更新**
   - カート内容が変わるたびに推薦カードを再計算

## 🛠️ トラブルシューティング

### カートや購入履歴がクリアされない

```bash
# 1. アプリケーションを停止（Ctrl+C）
# 2. セッションクリアスクリプトを実行
python init_customer.py
# → オプション2を選択

# 3. ブラウザのクッキーをクリア、またはシークレットモードで開く
# 4. アプリケーションを再起動
python app.py
```

### Gemini APIが動作しない

環境変数`GEMINI_API_KEY`が設定されていない場合、ルールベースのチャットボットにフォールバックします。
基本的な機能は使用できますが、自然な対話は制限されます。

### 決済エラーが発生する

1. PAY.JPのAPIキーが正しいか確認
2. `init_customer.py`を実行して顧客とカードが正しく登録されているか確認
3. `.env`ファイルに`DEFAULT_CUSTOMER_ID`が設定されているか確認

### カードが表示されない

```bash
# 初期セットアップを再実行
python init_customer.py
# → オプション1を選択
```

## 📁 プロジェクト構成

```
payjp-flask-demo-private/
├── app.py                 # メインアプリケーション
├── init_customer.py       # 初期セットアップスクリプト
├── requirements.txt       # Python依存関係
├── .env                   # 環境変数（要作成）
├── .gitignore            # Git除外設定
├── README.md             # このファイル
├── static/
│   ├── css/
│   │   └── style.css     # スタイルシート
│   └── js/
│       └── chat.js       # フロントエンドロジック
└── templates/
    ├── layout.html       # ベーステンプレート
    └── index.html        # メインページ
```

## 🔧 技術スタック

### バックエンド
- **Flask** - Webフレームワーク
- **PAY.JP Python SDK** - 決済処理
- **Google Generative AI** - Gemini API
- **Flask-Session** - セッション管理
- **python-dotenv** - 環境変数管理

### フロントエンド
- **HTML5/CSS3** - マークアップとスタイリング
- **Vanilla JavaScript** - インタラクション
- **Fetch API** - Ajax通信

### 決済
- **PAY.JP** - クレジットカード決済

### AI
- **Gemini 2.5 Flash Lite** - チャットボット
- **Function Calling** - 書籍リスト表示制御

## 🙏 参考

- [PAY.JP](https://pay.jp/) - 決済プラットフォーム
- [Google Gemini](https://ai.google.dev/) - AI API
- [Flask](https://flask.palletsprojects.com/) - Webフレームワーク
