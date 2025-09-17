import os
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Updater, CommandHandler, CallbackQueryHandler, CallbackContext

# =================================================================
# ||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||
#
#   تۆکنی بۆت لێرە دانراوە بەپێی داواکاریی بەکارهێنەر
#   تم وضع توكن البوت هنا بناءً على طلب المستخدم
#
TELEGRAM_TOKEN = "8187143139:AAFP-mmyabtKmm217ZYAHi7oVOM_NRjBHWI"
#
# ||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||
# =================================================================

# هذا المتغير لتخزين حالة الألعاب في المحادثات المختلفة
games = {}

def new_game(update: Update, context: CallbackContext):
    """بدء لعبة جديدة"""
    chat_id = update.message.chat_id
    
    # إنشاء لوحة اللعب ٤x٤
    board_size = 4
    board_buttons = []
    for i in range(board_size):
        row_buttons = []
        for j in range(board_size):
            row_buttons.append(InlineKeyboardButton(" ", callback_data=f'{i},{j}'))
        board_buttons.append(row_buttons)
    
    # تخزين معلومات اللعبة
    games[chat_id] = {
        'board': [[" " for _ in range(board_size)] for _ in range(board_size)],
        'turn': 'X', # اللاعب الأول دائمًا 'X'
        'player_x': update.message.from_user.first_name,
        'player_o': None, # بانتظار اللاعب الثاني
        'message_id': None,
        'board_size': board_size
    }
    
    reply_markup = InlineKeyboardMarkup(board_buttons)
    message_text = (
        f"بدأت لعبة إكس-أو (٤x٤)!\n"
        f"اللاعب {games[chat_id]['player_x']} (X) يبدأ.\n"
        f"بانتظار انضمام اللاعب الثاني (O)..."
    )
    message = update.message.reply_text(message_text, reply_markup=reply_markup)
    games[chat_id]['message_id'] = message.message_id


def button(update: Update, context: CallbackContext) -> None:
    """الاستجابة للضغط على الأزرار"""
    query = update.callback_query
    chat_id = query.message.chat_id
    user = query.from_user

    if chat_id not in games:
        query.answer("لم تبدأ أي لعبة! اكتب /new_game للبدء.", show_alert=True)
        return

    game = games[chat_id]
    
    # تحديد اللاعب الثاني
    if game['player_o'] is None and user.first_name != game['player_x']:
        game['player_o'] = user.first_name
        context.bot.edit_message_text(
            chat_id=chat_id,
            message_id=game['message_id'],
            text=f"اللعبة بين {game['player_x']} (X) و {game['player_o']} (O).\nالدور الآن لـ {game['turn']}."
        )

    # التحقق من دور اللاعب
    current_player_name = game['player_x'] if game['turn'] == 'X' else game['player_o']
    if not current_player_name: # إذا لم ينضم اللاعب الثاني بعد
        query.answer("الرجاء انتظار انضمام اللاعب الثاني.", show_alert=True)
        return
    if user.first_name != current_player_name:
        query.answer("ليس دورك!", show_alert=True)
        return

    row, col = map(int, query.data.split(','))

    if game['board'][row][col] == " ":
        game['board'][row][col] = game['turn']
        
        # التحقق من الفائز
        winner = check_winner(game['board'])
        if winner:
            end_game(update, context, winner)
            return
        
        # التحقق من التعادل
        if all(cell != " " for row_board in game['board'] for cell in row_board):
            end_game(update, context, "تعادل")
            return

        # تبديل الدور
        game['turn'] = 'O' if game['turn'] == 'X' else 'X'
        
        # تحديث لوحة اللعب
        update_board(update, context)
    else:
        query.answer("هذه الخانة ممتلئة!", show_alert=True)


def update_board(update: Update, context: CallbackContext):
    """تحديث لوحة اللعب"""
    query = update.callback_query
    chat_id = query.message.chat_id
    game = games[chat_id]

    board_buttons = []
    for i, row in enumerate(game['board']):
        row_buttons = []
        for j, cell in enumerate(row):
            row_buttons.append(InlineKeyboardButton(cell, callback_data=f'{i},{j}'))
        board_buttons.append(row_buttons)
    
    reply_markup = InlineKeyboardMarkup(board_buttons)
    next_player_name = game['player_x'] if game['turn'] == 'X' else game['player_o']
    
    text = (
        f"اللعبة بين {game['player_x']} (X) و {game['player_o']} (O).\n"
        f"الدور الآن لـ {next_player_name} ({game['turn']})."
    )
    
    context.bot.edit_message_text(
        chat_id=chat_id,
        message_id=game['message_id'],
        text=text,
        reply_markup=reply_markup
    )


def check_winner(board):
    """التحقق من فائز اللعبة (لوحة ٤x٤)"""
    size = len(board)
    # التحقق من الصفوف
    for r in range(size):
        if len(set(board[r])) == 1 and board[r][0] != " ":
            return board[r][0]
    
    # التحقق من الأعمدة
    for c in range(size):
        column = [board[r][c] for r in range(size)]
        if len(set(column)) == 1 and column[0] != " ":
            return column[0]
            
    # التحقق من القطر الرئيسي
    diag1 = [board[i][i] for i in range(size)]
    if len(set(diag1)) == 1 and diag1[0] != " ":
        return diag1[0]
        
    # التحقق من القطر العكسي
    diag2 = [board[i][size-1-i] for i in range(size)]
    if len(set(diag2)) == 1 and diag2[0] != " ":
        return diag2[0]
        
    return None


def end_game(update: Update, context: CallbackContext, result: str):
    """إنهاء اللعبة"""
    query = update.callback_query
    chat_id = query.message.chat_id
    game = games[chat_id]

    if result == "تعادل":
        text = f"انتهت اللعبة بالتعادل!\nلبدء لعبة جديدة: /new_game"
    else:
        winner_name = game['player_x'] if result == 'X' else game['player_o']
        text = f"انتهت اللعبة!\nالفائز: {winner_name} ({result})\nلبدء لعبة جديدة: /new_game"

    context.bot.edit_message_text(
        chat_id=chat_id,
        message_id=game['message_id'],
        text=text,
        reply_markup=None # إزالة الأزرار
    )
    # حذف اللعبة من الذاكرة
    del games[chat_id]


def main() -> None:
    """بدء وتشغيل البوت"""
    updater = Updater(TELEGRAM_TOKEN)
    dispatcher = updater.dispatcher

    dispatcher.add_handler(CommandHandler("start", new_game))
    dispatcher.add_handler(CommandHandler("new_game", new_game))
    dispatcher.add_handler(CallbackQueryHandler(button))

    # بدء البوت
    updater.start_polling()
    updater.idle()


if __name__ == '__main__':
    main()
