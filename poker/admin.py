from django.contrib import admin
from .models import (
    GameTransaction,
    SlotMachine ,
    SlotSpin,
    PlayerProfile,

)

admin.site.register(PlayerProfile)
admin.site.register(GameTransaction)
admin.site.register(SlotMachine)
admin.site.register(SlotSpin)

# Register your models here.
