# Mierka referencie 1.0.1

Doplnok pre Blender 5.3 na kalibráciu referenčnej fotografie podľa dvoch bodov.

## Inštalácia

1. V Blenderi otvor **Edit → Preferences → Get Extensions**.
2. V menu vpravo hore vyber **Install from Disk…** a otvor ZIP doplnku.
3. Ak sa doplnok automaticky nezapne, zapni **Mierka referencie** v sekcii **Add-ons**.

## Kalibrácia

1. V 3D pohľade pridaj fotografiu cez **Shift+A → Image → Reference** alebo vyber už pridaný referenčný obrázok. Klikanie je najpohodlnejšie v ortografickom pohľade kolmo na fotku.
2. Stlač **N** a otvor **Referencia → Mierka referencie**.
3. Klikni na **Vybrať dva body**, potom na dva body na fotke. Výber zrušíš klávesom **Esc**.
4. V bočnom paneli zadaj ich skutočnú vzdialenosť do poľa **Vzdialenosť (mm)** a klikni na **Použiť vzdialenosť**. Prvý bod zostane na mieste. Pri jednotkách **None** sa použije 1 Blender jednotka = 1 meter.

Vzdialenosť môžeš kedykoľvek upraviť v tom istom poli a znova kliknúť na **Použiť vzdialenosť**. Doplnok si vybrané body pamätá aj po otvorení uloženého projektu. Pri obrázkoch kalibrovaných vo verzii 1.0.0 vyber body ešte raz.

Zelený stav **Kalibrované** znamená, že fyzická veľkosť obrázka sedí s uloženou kalibráciou. Mierka pri transformáciách sa po potvrdení zamkne. Polohu a natočenie môžeš upravovať. Ak zmeníš fyzickú veľkosť, napríklad cez **Size** v nastaveniach obrázka, stav sa prepne na červené **Nekalibrované**. Pôvodnú kalibráciu obnovíš návratom k rovnakej veľkosti alebo novým meraním. Stav sa ukladá v súbore `.blend`.

Kalibrácia rovnomerne mení veľkosť fotky. Pri fotení daj pravítko do rovnakej roviny ako plochu, ktorú chceš obkresliť.
