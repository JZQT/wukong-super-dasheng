# Super Dasheng · 超级大圣

[![简体中文 · CN](https://img.shields.io/badge/%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-CN-c23b32?labelColor=353942)](README.md "简体中文") [![English · EN](https://img.shields.io/badge/English-EN-2166aa?labelColor=353942)](README.en.md "English")

A single-player mod for **Black Myth: Wukong**. In **[v2.14](#curios)**, four Curios give you the effects of 32. If you’ve unlocked a fifth slot, you can swap that Curio to suit each fight.

Wear the Mythical Monkey King armor to build Focus, stack damage, and drink from your gourd while sprinting. Equip [Non-Void](#non-void-spirit) to gain five passive effects at once.

The Qing-Tian Gourd holds five sips, and Loong Balm combines the effects of seven drinks while keeping all four Soak slots free. You can also carry **10 times as many** of each of the 22 [consumable medicines](#medicines).

**[Download the latest PAK](https://github.com/JZQT/wukong-super-dasheng/releases/latest/download/super_dasheng_1_P.pak)** · [Latest release](https://github.com/JZQT/wukong-super-dasheng/releases/latest) · [All versions](https://github.com/JZQT/wukong-super-dasheng/releases)

**[v2.14](https://github.com/JZQT/wukong-super-dasheng/releases/tag/v2.14)** · PC (Steam) · Game build **1.0.21.23831**

Install only `super_dasheng_1_P.pak`. You can skip the source code and earlier releases. You still need to obtain the Curios, armor, Spirit, gourd, and drink in the game.

> **Playing in English?** Only the Simplified Chinese tooltips have been updated. See the English effect lists for [Curios](#curios), [Non-Void](#non-void-spirit), and [Loong Balm](#qing-tian-gourd-and-loong-balm) below. The gameplay changes work in English too.

## Installation

1. **Close the game.** In your Steam Library, right-click **Black Myth: Wukong** and select **Manage → Browse local files**.
2. **Install the PAK.** Open `b1\Content\Paks` and create a folder named `~mods` if it doesn’t exist. Place the downloaded file directly inside it. Keep the filename exactly as shown.
   ```text
   BlackMythWukong\b1\Content\Paks\~mods\super_dasheng_1_P.pak
   ```
3. **Set the launch option.** In Steam, right-click the game and open **Properties → General → Launch Options**. Enter `-fileopenlog`. If you already have other options, add a space before appending it.
4. **Check that the mod loaded.** Equip **Amber Prayer Beads** and check for an extra 30 maximum Mana and 30 maximum Stamina. If you don’t have the beads yet, try drinking while sprinting in the Mythical **Gold Suozi Armor**.

> **Upgrading?** Move older copies of Super Dasheng out of the game directory first. Check for `dasheng_xingzhe_P.pak`, `super_dasheng.pak`, and any standalone Dry Spirit mod. Keep only one Super Dasheng PAK. The `_1_P` suffix matters for load order.

## Curios

**Each enhanced Curio works on its own.** It keeps its original effect and adds one copy of each of seven other Curios’ effects. You can leave those seven unequipped. The usual conditions still apply, including the pairing bonus for wearing Gold Sun Crow and Jade Moon Rabbit together.

| Equip | Best for | Highlights |
| --- | --- | --- |
| Gold Sun Crow | Offense | More Attack, Critical Hit Chance, and Critical Hit Damage, with bonuses for consecutive hits, full Health, or low Health |
| Jade Moon Rabbit | Defense | +14 Defense, +17 to each of the Four Banes resistances, and extra Defense in water |
| Amber Prayer Beads | Exploring and farming | Lower Focus thresholds, +30 maximum Stamina and Mana each, faster movement, and better rewards from enemies |
| Fragment of the Ocean-Settling Pillar | Great Sage form and transformations | Longer transformations, shorter spell cooldowns, retaliation, protection from a fatal blow, and damage reduction with an empty gourd |

<details>
<summary><strong>Gold Sun Crow</strong> · All eight effects</summary>

| Source | Effect |
| --- | --- |
| Gold Sun Crow | Deal 1% more damage, rising to 3% with Jade Moon Rabbit equipped. |
| White Seashell Waist Chain | Gain 5 Attack. |
| Cat’s Eye Beads | Gain 3% Critical Hit Chance. |
| Beast Buddha | Gain 9% Critical Hit Damage. |
| Tiger Tally | Consecutive hits briefly increase the damage you deal. |
| Gold Button | Gain 15 Attack at full Health. |
| Tablet of the Three Supremes | Gain Critical Hit Chance at low Health. |
| Spine in the Sack | Deal more Poison Damage. |

</details>

<details>
<summary><strong>Jade Moon Rabbit</strong> · All eight effects</summary>

| Source | Effect |
| --- | --- |
| Jade Moon Rabbit | Take 1% less damage, rising to 3% with Gold Sun Crow equipped. |
| Agate Jar | Gain 14 Defense. |
| Bronze Buddha Pendant | Gain 5 resistance to each of the Four Banes. |
| Thunderstone | Gain 12 Shock Resistance. |
| Frostsprout Twig | Gain 12 Chill Resistance. |
| Cuo Jin-Yin Belt Hook | Gain 12 Poison Resistance. |
| Flame Orb | Gain 12 Burn Resistance. |
| Waterward Orb | Gain extra Defense in water. |

</details>

<details>
<summary><strong>Amber Prayer Beads</strong> · All eight effects</summary>

| Source | Effect |
| --- | --- |
| Amber Prayer Beads | Reach the next Focus Point with less Focus. |
| Fine China Tea Bowl | Recover Stamina faster. |
| Back Scratcher | Gain 30 maximum Stamina. |
| Thunderflame Seal | Gain 30 maximum Mana. |
| Wind Chime | Move faster. |
| Goldflora Hairpin | Earn more Will from defeated enemies. |
| Golden Carp | Increase the chance that defeated enemies drop materials. |
| Celestial Registry Tablet | Earn more experience from defeated enemies. |

</details>

<details>
<summary><strong>Fragment of the Ocean-Settling Pillar</strong> · All eight effects</summary>

| Source | Effect |
| --- | --- |
| Fragment of the Ocean-Settling Pillar | Stay in Great Sage form longer and gain more Attack in that form. |
| Maitreya’s Orb | Land enough hits to survive the next fatal blow. |
| Gold Spikeplate | Gain 32 Defense and damage nearby enemies when you take a hit. |
| Boshan Censer | Take less damage while your gourd is empty. |
| Tridacna Pendant | Reduce spell cooldowns. |
| Snow Fox Brush | Stay transformed longer. |
| Daoist’s Basket of Fire and Water | Gain Attack during transformations that inflict Burn or Chill. |
| Virtuous Bamboo Engraving | Recover Might faster. |

</details>

**What goes in the fifth slot?** Try Tiger Tendon Belt or Stone Tiger Tally if you often See Through attacks. Equip Celestial Birthstone Fragment to ignore an enemy’s Four Banes resistances. All three remain separate. If you also equip a source Curio listed above, the original stacking rules still apply.

In-game testing confirmed the effects of all four Curios and all eight lines of each Simplified Chinese tooltip. Curios keep their original status icons, including the indicator when Maitreya’s Orb is ready.

## Mythical Monkey King armor

### Five sets in one

The Mythical Monkey King set (Heaven’s Equal) keeps both of its original bonuses and gains eight more from the Pilgrim, Golden, Iron, and Old Monkey King sets. **Wearing all four armor pieces gives you nine bonuses with any weapon. Equip Jingubang as your fifth piece to unlock all ten.**

| Pieces | Source set | Bonus unlocked |
| --- | --- | --- |
| 2 | Pilgrim | Sprint faster. |
| 2 | Golden | Using a Spirit Skill or Vessel briefly boosts Attack. |
| 2 | Iron | The Nick of Time talent grants more Focus when you deflect an attack with Rock Solid. |
| 3 | Monkey King | Casting a spell briefly increases Critical Hit Chance. |
| 4 | Pilgrim | Gain one stack of bonus damage per second while sprinting, up to ten stacks. The stacks fade shortly after you stop sprinting. |
| 4 | Pilgrim | Gain a small amount of Focus every second while sprinting. |
| 4 | Golden | Critical hits and kills restore a small amount of Qi. |
| 4 | Iron | Deflecting an attack with Rock Solid shortens its cooldown. |
| 4 | Old Monkey King (Common) | Each unlocked Relic perk increases the Defense of your armor. |
| 5 | Monkey King | Critical hits slightly reduce the cooldowns of all spells. |

### Unique effects on individual pieces

Each piece grants its own effect even when mixed with other sets. The armor keeps its original appearance and base stats.

| Armor piece | Unique effect | Borrowed from |
| --- | --- | --- |
| Golden Feng-Tail Crown | Makes Perfect Dodges easier to perform. | See No Evil |
| Gold Suozi Armor | Lets you drink from your gourd while sprinting. | Pilgrim’s Headband |
| Dian-Cui Loong-Soaring Bracers | Each stored Focus Point you spend briefly increases Critical Hit Chance. | Mythical Ochre Armguard |
| Lotus Silk Cloudtreaders | Gradually restores Health when you’re low. Healing is stronger in water. | Mythical Serpentscale Battlerobe |

## Qing-Tian Gourd and Loong Balm

The **Qing-Tian Gourd** now holds five sips instead of one. It still replenishes one sip every 30 seconds until full. Your gourd determines how many sips you get. Your drink determines how many Soaks you can equip.

Each sip of **Loong Balm** instantly restores 30% of your maximum Health and boosts your next attack within six seconds. It also grants the six effects below, **leaving all four Soak slots free**.

| Source drink | Additional effect |
| --- | --- |
| Dry Spirit | Restores 6% of maximum Health every second for eight seconds. |
| Jade Essence | Restores 20 Mana. |
| Sunset of the Nine Skies | Restores 15 Qi for your Spirit and 20 Qi for your Vessel. |
| Bluebridge Romance | Increases movement speed for 15 seconds. |
| Worryfree Brew | At 20% Health or less before the sip, restores an extra 36% of maximum Health. |
| Pinebrew | At 50% Health or more before the sip, grants 75 Focus. |

The other drinks’ base healing does not stack with Loong Balm’s instant heal. Sour Wine and A Thousand Days Inebriation are excluded.

## Non-Void Spirit

Non-Void keeps its original Stamina recovery effect and gains four more passives from the Spirits below. The added effects improve when Non-Void reaches ranks 4 and 6. Its active skill, Qi cost, and cultivation materials stay the same.

[v2.13](https://github.com/JZQT/wukong-super-dasheng/releases/tag/v2.13) added the four passives. [v2.13.1](https://github.com/JZQT/wukong-super-dasheng/releases/tag/v2.13.1) only changes the Simplified Chinese tooltip. In-game testing confirmed that all five lines fit, each showing the source Spirit and its effect.

| Source Spirit | Equipped effect |
| --- | --- |
| Non-Void | Recover a little Stamina when hit. |
| Centipede Guai | Move faster. |
| Verdant Glow | Gradually recover Health. |
| Earth Wolf | Gain extra Focus when you hit an enemy. |
| Charface | Build Focus faster while charging. |

## Medicines

**New in v2.12** · Each of the 22 consumable medicines has a **10× carry limit**. The increase has been confirmed in-game.

| Original limit per medicine | Modded limit per medicine | Medicines in this group |
| ---: | ---: | ---: |
| 1 | **10** | 6 |
| 3 | **30** | 4 |
| 6 | **60** | 6 |
| 9 | **90** | 6 |

You still need to obtain the medicines yourself. Rest at a Keeper’s Shrine to refill from storage. For example, if you own four pills in total and the new limit is ten, you can carry all four. Medicine effects, crafting costs, and permanent stat upgrades are unchanged.

## FAQ

**Why do I see buff icons for Loong Balm but none for the bracers or boots?**

Loong Balm has icons for its movement speed and next-attack buffs. The two armor effects have no separate icons. To check the bracers, spend Focus Points you’ve already built up and immediately check your Critical Hit Chance. To check the boots, watch your Health bar when you’re below half Health.

**Some effects are missing. What should I check?**

Check the PAK filename, folder, and Steam launch option first. Then temporarily move other mods that change Curios, armor, set bonuses, Spirits, talents, gourds, drinks, or medicines out of the game directory. Another mod that edits the item table can override both the medicine limits and Loong Balm’s description. The Simplified Chinese text can also conflict with translation mods. An unchanged English tooltip alone does not mean the mod failed to load.

**How do I uninstall or roll back?**

Close the game and move `super_dasheng_1_P.pak` out of the game directory. Remove `-fileopenlog` if no other mod needs it. To roll back, download a PAK from [All versions](https://github.com/JZQT/wukong-super-dasheng/releases) and follow that release’s installation instructions.

---

Values are taken from the v2.14 configuration. The bracer and boot effects and Worryfree Brew’s low-Health bonus still need in-game confirmation.

[Changelog (Chinese)](CHANGELOG.md) · [SHA-256 checksums](releases.sha256) · [Build and verification guide (Chinese)](BUILDING.md)
