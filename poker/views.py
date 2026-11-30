import random
from django.shortcuts import render
from django.contrib.auth import login, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.shortcuts import render , redirect
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from decimal import Decimal
from django.db import transaction
from .models import PlayerProfile, SlotMachine, SlotSpin, GameTransaction
def home(request):
    return render(request, 'casino/home.html')
from .models import  SlotMachine


def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = UserCreationForm()

    return render(request, 'register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(
            request,
            data=request.POST
        )

        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('home')
    else:
        form = AuthenticationForm()

    return render(request, 'login.html', {'form': form})


def logout_view(request):
    if request.method == 'POST':
        logout(request)

    return redirect('home')


def home(request):
   
    slot_machines = SlotMachine.objects.filter(is_active=True)

    context = {
    
        "slot_machines": slot_machines,
    }

    return render(request, "home.html", context)

@login_required
def play_slots(request, machine_id):
    machine = get_object_or_404(SlotMachine, id=machine_id, is_active=True)

    profile, created = PlayerProfile.objects.get_or_create(
    user=request.user,
    defaults={'balance': 1000}
)
    if request.method == 'POST':
        try:
            bet = Decimal(request.POST.get('bet_amount', 0))
        except ValueError:
            messages.error(request, "Некорректная сумма ставки.")
            return redirect('slots_page', machine_id=machine.id)

        if bet < machine.min_bet or bet > machine.max_bet:
            messages.error(request, f"Ставка должна быть в пределах от {machine.min_bet} до {machine.max_bet}")
            return redirect('slots_page', machine_id=machine.id)

        if profile.balance < bet:
            messages.error(request, "Недостаточно средств для ставки!")
            return redirect('slots_page', machine_id=machine.id)


        symbols = ['🍒', '🍋', '🔔', '7️⃣']
        reel1 = random.choice(symbols)
        reel2 = random.choice(symbols)
        reel3 = random.choice(symbols)
        combination_str = f"{reel1} | {reel2} | {reel3}"

      
        win_amount = Decimal('0.00')
        if reel1 == reel2 == reel3:
            if reel1 == '7️⃣':
                win_amount = bet * 10  
            else:
                win_amount = bet * 3  
        elif reel1 == reel2 or reel2 == reel3 or reel1 == reel3:
            win_amount = bet * Decimal('1.5') 


          
            balance_change = win_amount - bet
            profile.balance += balance_change
            profile.save()

  
            SlotSpin.objects.create(
                player=profile,
                machine=machine,
                bet_amount=bet,
                win_amount=win_amount,
                combination=combination_str
            )

    
            if balance_change != 0:
                GameTransaction.objects.create(
                    player=profile,
                    amount=balance_change,
                    game_type='SLOTS',
                    description=f"Крутка на автомате {machine.name}. Результат: {combination_str}"
                )

        if win_amount > 0:
            messages.success(request, f"Победа! Выпало [{combination_str}]. Вы выиграли {win_amount}!")
        else:
            messages.error(request, f"Увы! Выпало [{combination_str}]. Ставка {bet} потеряна.")


    last_spin = SlotSpin.objects.filter(player=profile, machine=machine).last()

    context = {
        'machine': machine,
        'profile': profile,
        'last_spin': last_spin
    }






def durak(request):
    if request.method == "POST" and request.POST.get("action") == "restart":
        request.session.pop("durak_game_v2", None)

    if "durak_game_v2" not in request.session:
        deck = [
            {"rank": rank, "suit": suit}
            for suit in ["♠", "♥", "♦", "♣"]
            for rank in ["6", "7", "8", "9", "10", "В", "Д", "К", "Т"]
        ]

        random.shuffle(deck)

        player = deck[:6]
        bot = deck[6:12]
        trump = deck[12]["suit"]

        request.session["durak_game_v2"] = {
            "deck": deck[13:],
            "player": player,
            "bot": bot,
            "trump": trump,
            "table": [],
            "turn": "player",
            "message": "Твій хід! Вибери карту."
        }

    game = request.session["durak_game_v2"]

    if request.method == "POST":
        action = request.POST.get("action")
        card_index = request.POST.get("card")

        if action == "restart":
            request.session.pop("durak_game_v2", None)
            return redirect("durak")

        if action == "attack" and game["turn"] == "player":
            try:
                index = int(card_index)
                card = game["player"].pop(index)
            except (ValueError, IndexError, TypeError):
                return redirect("durak")

            game["table"].append({
                "attack": card,
                "defense": None
            })

            # Бот шукає карту, якою можна побити
            attack = card
            options = []

            for i, bot_card in enumerate(game["bot"]):
                if bot_card["suit"] == attack["suit"] and \
                        bot_card["rank"] > attack["rank"]:
                    options.append((i, bot_card))

                elif bot_card["suit"] == game["trump"] and \
                        attack["suit"] != game["trump"]:
                    options.append((i, bot_card))

            if options:
                options.sort(
                    key=lambda item: (
                        item[1]["suit"] == game["trump"],
                        item[1]["rank"]
                    )
                )
                bot_index, defense = options[0]
                game["bot"].pop(bot_index)
                game["table"][-1]["defense"] = defense
                game["message"] = "Бот побив твою карту! Твій наступний хід."
                game["turn"] = "player"
            else:
                game["bot"].extend(
                    [game["table"][0]["attack"]]
                )
                game["table"] = []
                game["message"] = "Бот забрав карту! Тепер твій хід."
                game["turn"] = "player"

        elif action == "finish" and game["turn"] == "player":
            game["table"] = []
            game["turn"] = "player"
            game["message"] = "Раунд завершено. Твоя черга атакувати."

        elif action == "take" and game["turn"] == "player":
            for pair in game["table"]:
                game["player"].append(pair["attack"])
                if pair["defense"]:
                    game["player"].append(pair["defense"])

            game["table"] = []
            game["turn"] = "bot"
            game["message"] = "Ти забрав карти. Бот атакує."

            if game["bot"]:
                card = game["bot"].pop(0)
                game["table"].append({
                    "attack": card,
                    "defense": None
                })
                game["turn"] = "player"

        # Добір карт після ходу
        for hand in [game["player"], game["bot"]]:
            while len(hand) < 6 and game["deck"]:
                hand.append(game["deck"].pop(0))

        if not game["deck"]:
            if not game["player"]:
                game["message"] = "Ти переміг!"
            elif not game["bot"]:
                game["message"] = "Бот переміг!"

        request.session["durak_game"] = game
        request.session.modified = True

        return redirect("durak")

    return render(request, "durak.html", {"game": game})


    return render(request, 'slots.html', context)
    return redirect('slots_page', machine_i=machine.id)