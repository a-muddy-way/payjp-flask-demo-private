// DOM要素の取得
const chatMessages = document.getElementById('chat-messages');
const chatInput = document.getElementById('chat-input');
const sendBtn = document.getElementById('send-btn');
const booksList = document.getElementById('books-list');
const cartItems = document.getElementById('cart-items');
const cartTotal = document.getElementById('cart-total');
const paymentSection = document.getElementById('payment-section');
const checkoutForm = document.getElementById('checkout-form');
const purchaseHistoryItems = document.getElementById('purchase-history-items');

// 初期化
let cart = [];
let purchaseHistory = [];
let currentRecommendedCardId = null;  // 現在推薦されているカードID

// ページ読み込み時にカートと購入履歴を取得（書籍は初期非表示）
document.addEventListener('DOMContentLoaded', () => {
    // loadBooks(); // 初期状態では読み込まない
    loadCart();
    loadPurchaseHistory();

    // 書籍リストを初期非表示（セクションは表示、リストのみ非表示）
    if (booksList) {
        booksList.style.display = 'none';
    }

    // Enterキーでメッセージ送信
    chatInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            sendMessage();
        }
    });

    // 送信ボタンのクリックイベント
    sendBtn.addEventListener('click', sendMessage);

    // 決済フォームの送信イベント
    if (checkoutForm) {
        checkoutForm.addEventListener('submit', handleCheckout);
    }
});

// 決済処理（Ajax）
async function handleCheckout(event) {
    event.preventDefault();

    const submitButton = document.getElementById('submit-button');
    const originalText = submitButton.textContent;

    // ボタンを無効化
    submitButton.disabled = true;
    submitButton.textContent = '処理中...';

    try {
        const response = await fetch('/pay', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });

        const data = await response.json();

        if (data.success) {
            // 決済成功
            addBotMessage(`✓ 決済が完了しました！\n合計金額: ¥${data.amount.toLocaleString()}\n決済ID: ${data.charge_id}`);

            // カートをクリア
            cart = [];
            updateCartDisplay();

            // 購入履歴を更新
            await loadPurchaseHistory();

            // 成功メッセージを表示
            showSuccessMessage('決済が完了しました！');
        } else {
            // エラー表示
            addBotMessage(`✗ 決済に失敗しました: ${data.error}`);
            showErrorMessage(data.error);
        }
    } catch (error) {
        console.error('決済エラー:', error);
        addBotMessage('✗ 決済処理中にエラーが発生しました。');
        showErrorMessage('決済処理中にエラーが発生しました。');
    } finally {
        // ボタンを有効化
        submitButton.disabled = false;
        submitButton.textContent = originalText;
    }
}

// 購入履歴を読み込み
async function loadPurchaseHistory() {
    try {
        const response = await fetch('/api/purchase-history');
        const data = await response.json();
        purchaseHistory = data.history;
        updatePurchaseHistoryDisplay();
    } catch (error) {
        console.error('購入履歴の読み込みに失敗しました:', error);
    }
}

// 購入履歴表示を更新
function updatePurchaseHistoryDisplay() {
    if (purchaseHistory.length === 0) {
        purchaseHistoryItems.innerHTML = `
            <div class="empty-history">
                <p style="text-align: center; color: var(--text-secondary); padding: 20px;">購入履歴はありません</p>
            </div>
        `;
    } else {
        purchaseHistoryItems.innerHTML = purchaseHistory.map(purchase => `
            <div class="purchase-item">
                <div class="purchase-header">
                    <div class="purchase-date">${purchase.date}</div>
                    <div class="purchase-total">¥${purchase.total.toLocaleString()}</div>
                </div>
                <div class="purchase-items-list">
                    ${purchase.items.map(item => `
                        <div class="purchase-book-item">
                            <span>${item.title}</span>
                            <span>¥${item.price.toLocaleString()} × ${item.quantity}</span>
                        </div>
                    `).join('')}
                </div>
                <div class="purchase-id">決済ID: ${purchase.id}</div>
            </div>
        `).join('');
    }
}

// 成功メッセージを表示
function showSuccessMessage(message) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'toast-message success';
    messageDiv.textContent = message;
    document.body.appendChild(messageDiv);

    setTimeout(() => {
        messageDiv.classList.add('show');
    }, 100);

    setTimeout(() => {
        messageDiv.classList.remove('show');
        setTimeout(() => {
            messageDiv.remove();
        }, 300);
    }, 3000);
}

// エラーメッセージを表示
function showErrorMessage(message) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'toast-message error';
    messageDiv.textContent = message;
    document.body.appendChild(messageDiv);

    setTimeout(() => {
        messageDiv.classList.add('show');
    }, 100);

    setTimeout(() => {
        messageDiv.classList.remove('show');
        setTimeout(() => {
            messageDiv.remove();
        }, 300);
    }, 3000);
}

// カードを選択
async function selectCard(cardId) {
    try {
        const response = await fetch('/api/select-card', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ card_id: cardId })
        });

        const data = await response.json();
        if (data.success) {
            // 全カードの選択状態を更新
            document.querySelectorAll('.card-item').forEach(card => {
                card.classList.remove('selected');
                const badge = card.querySelector('.selected-badge');
                if (badge) {
                    badge.remove();
                }
            });

            // 選択されたカードをハイライト
            const selectedCard = document.querySelector(`[data-card-id="${cardId}"]`);
            if (selectedCard) {
                selectedCard.classList.add('selected');
                const header = selectedCard.querySelector('.card-header');
                if (header && !header.querySelector('.selected-badge')) {
                    const badge = document.createElement('span');
                    badge.className = 'selected-badge';
                    badge.textContent = '✓ 選択中';
                    header.appendChild(badge);
                }
            }

            showSuccessMessage('カードを選択しました');

            // カード推薦情報を処理
            if (data.recommended_card) {
                currentRecommendedCardId = data.recommended_card.card_id;

                // 推薦カードと異なる場合は通知
                if (cardId !== data.recommended_card.card_id) {
                    // もしもfeatureに"還元率"が含まれている場合は、featureを出力しない
                    let message;
                    if (data.recommended_card.feature.includes("還元率")) {
                        message = `💡 よりお得なカードがあります!\n${data.recommended_card.brand} (${data.recommended_card.issuer})\n${data.recommended_card.reason}`;
                    } else {
                        message = `💡 よりお得なカードがあります!\n${data.recommended_card.brand} (${data.recommended_card.issuer})\n${data.recommended_card.reason}\n${data.recommended_card.feature}`;
                    }
                    addBotMessage(message);
                }

                // UIを更新
                updateRecommendedCardUI(data.recommended_card.card_id);
            }
        }
    } catch (error) {
        console.error('カード選択エラー:', error);
        showErrorMessage('カードの選択に失敗しました');
    }
}

// 推薨カードUIを更新
function updateRecommendedCardUI(recommendedCardId) {
    const cardSelect = document.getElementById('card-select');
    const betterCardMessage = document.getElementById('better-card-message');

    if (!cardSelect) return;

    // 全オプションから推薨クラスを削除
    Array.from(cardSelect.options).forEach(option => {
        option.classList.remove('recommended-card-option');
    });

    // 推薨カードにクラスを追加
    const recommendedOption = Array.from(cardSelect.options).find(option => option.value === recommendedCardId);
    if (recommendedOption) {
        recommendedOption.classList.add('recommended-card-option');
    }

    // 選択中のカードと推薨カードが異なる場合はメッセージを表示
    const selectedCardId = cardSelect.value;
    if (betterCardMessage) {
        if (selectedCardId !== recommendedCardId) {
            betterCardMessage.style.display = 'block';
        } else {
            betterCardMessage.style.display = 'none';
        }
    }
}


// 書籍一覧を読み込み
async function loadBooks() {
    try {
        const response = await fetch('/api/books');
        const data = await response.json();
        displayBooks(data.books);
    } catch (error) {
        console.error('書籍の読み込みに失敗しました:', error);
    }
}

// 書籍を表示
function displayBooks(books) {
    booksList.innerHTML = books.map(book => `
        <div class="book-card">
            <img src="${book.image}" alt="${book.title}" class="book-image">
            <div class="book-title">${book.title}</div>
            <div class="book-author">著者: ${book.author}</div>
            <div class="book-description">${book.description}</div>
            <div class="book-price">¥${book.price.toLocaleString()}</div>
            <button class="add-to-cart-btn" onclick="addToCart(${book.id})">
                カートに追加
            </button>
        </div>
    `).join('');
}

// カートに追加
async function addToCart(bookId) {
    try {
        const response = await fetch('/api/cart/add', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ book_id: bookId })
        });

        const data = await response.json();
        if (data.success) {
            cart = data.cart;
            updateCartDisplay();

            // チャットにメッセージを追加
            addBotMessage('カートに追加しました!');

            // カード推薦情報を処理
            if (data.recommended_card) {
                currentRecommendedCardId = data.recommended_card.card_id;
                const message = `💳 購入にはこのカードの利用がおすすめです！\n${data.recommended_card.brand} (${data.recommended_card.issuer})\n${data.recommended_card.reason}\n${data.recommended_card.feature}`;
                addBotMessage(message);

                // UIを更新
                updateRecommendedCardUI(data.recommended_card.card_id);
            }
        }
    } catch (error) {
        console.error('カートへの追加に失敗しました:', error);
        addBotMessage('エラーが発生しました。もう一度お試しください。');
    }
}

// カートから削除
async function removeFromCart(bookId) {
    try {
        const response = await fetch('/api/cart/remove', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ book_id: bookId })
        });

        const data = await response.json();
        if (data.success) {
            cart = data.cart;
            updateCartDisplay();
            addBotMessage('カートから削除しました。');
        }
    } catch (error) {
        console.error('カートからの削除に失敗しました:', error);
    }
}

// カート内の数量を更新
async function updateQuantity(bookId, quantity) {
    try {
        const response = await fetch('/api/cart/update', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ book_id: bookId, quantity: quantity })
        });

        const data = await response.json();
        if (data.success) {
            cart = data.cart;
            updateCartDisplay();
        }
    } catch (error) {
        console.error('数量の更新に失敗しました:', error);
    }
}

// カートを読み込み
async function loadCart() {
    try {
        const response = await fetch('/api/cart/get');
        const data = await response.json();
        cart = data.cart;
        updateCartDisplay();
    } catch (error) {
        console.error('カートの読み込みに失敗しました:', error);
    }
}

// カート表示を更新
function updateCartDisplay() {
    if (cart.length === 0) {
        cartItems.innerHTML = `
            <div class="empty-cart">
                <p>カートは空です</p>
                <p style="font-size: 0.9rem; margin-top: 10px;">書籍を追加してください</p>
            </div>
        `;
        cartTotal.textContent = '¥0';

        // 決済セクションを非表示
        if (paymentSection) {
            paymentSection.style.display = 'none';
        }
    } else {
        cartItems.innerHTML = cart.map(item => `
            <div class="cart-item">
                <div class="cart-item-header">
                    <div class="cart-item-title">${item.title}</div>
                    <button class="remove-btn" onclick="removeFromCart(${item.id})">削除</button>
                </div>
                <div class="cart-item-details">
                    <div class="quantity-control">
                        <button class="quantity-btn" onclick="updateQuantity(${item.id}, ${item.quantity - 1})">-</button>
                        <span>数量: ${item.quantity}</span>
                        <button class="quantity-btn" onclick="updateQuantity(${item.id}, ${item.quantity + 1})">+</button>
                    </div>
                    <div>¥${(item.price * item.quantity).toLocaleString()}</div>
                </div>
            </div>
        `).join('');

        // 合計金額を計算
        const total = cart.reduce((sum, item) => sum + (item.price * item.quantity), 0);
        cartTotal.textContent = `¥${total.toLocaleString()}`;

        // 決済セクションを表示
        if (paymentSection) {
            paymentSection.style.display = 'block';
        }
    }
}

// メッセージを送信
async function sendMessage() {
    const message = chatInput.value.trim();
    if (!message) return;

    // ユーザーメッセージを表示
    addUserMessage(message);
    chatInput.value = '';

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ message: message })
        });

        const data = await response.json();
        addBotMessage(data.response);

        // show_booksフラグがtrueの場合、書籍リストを表示
        console.log('show_books flag:', data.show_books);
        if (data.show_books) {
            console.log('書籍リストを表示します');
            if (booksList) {
                booksList.style.display = 'block';
                console.log('books-list display set to block');

                // 書籍データをまだ読み込んでいない場合は読み込む
                if (booksList.children.length === 0) {
                    console.log('書籍データを読み込みます');
                    loadBooks();
                }
            } else {
                console.error('books-list not found');
            }
        }
    } catch (error) {
        console.error('メッセージの送信に失敗しました:', error);
        addBotMessage('エラーが発生しました。もう一度お試しください。');
    }
}

// ユーザーメッセージを追加
function addUserMessage(text) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message user';
    messageDiv.innerHTML = `
        <div class="message-label">あなた</div>
        <div class="message-text">${escapeHtml(text)}</div>
    `;
    chatMessages.appendChild(messageDiv);
    scrollToBottom();
}

// ボットメッセージを追加
function addBotMessage(text) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message bot';
    messageDiv.innerHTML = `
        <div class="message-label">アシスタント</div>
        <div class="message-text">${escapeHtml(text)}</div>
    `;
    chatMessages.appendChild(messageDiv);
    scrollToBottom();
}

// チャットを最下部にスクロール
function scrollToBottom() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// HTMLエスケープ
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
