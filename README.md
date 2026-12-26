# Mierka referencie 1.1.0

Doplnok pre Blender 5.3 na kalibráciu referenčnej fotografie alebo importovaných SVG kriviek podľa dvoch bodov.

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

## Kalibrácia SVG

1. Importuj SVG ako **Scalable Vector Graphics (.svg)**, aby vznikli krivky.
2. V režime **Object Mode** vyber všetky krivky, ktoré chceš škálovať spolu. Pri bežnom importe SVG použi pohľad zhora (**NumPad 7**).
3. V paneli **Referencia** klikni na **Vybrať dva body** a klikni na dva známe body obrysu. Kliky sa premietajú do roviny aktívnej krivky.
4. Zadaj vzdialenosť v milimetroch a klikni na **Použiť vzdialenosť**. Prvý bod zostane na mieste a všetky vybrané krivky sa zmenia rovnakým faktorom, vrátane rozostupov medzi nimi.

Pri ďalšej zmene vzdialenosti vyber rovnaké krivky a ponechaj rovnakú aktívnu krivku. Ak potrebuješ mesh, po kalibrácii použi **Object → Convert → Mesh**.
