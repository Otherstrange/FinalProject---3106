import asyncio
import requests

sets = requests.get("https://play.pokemonshowdown.com/data/sets/gen9.json").json()

from poke_env.player import RandomPlayer
from poke_env.player import SimpleHeuristicsPlayer


async def main():
    player_1 = SimpleHeuristicsPlayer(team=
        """
            Arceus-Bug  
            Ability: Multitype  
            EVs: 24 HP  
            IVs: 0 Atk  
            - Aura Sphere
        """,
        battle_format='gen9ou'
    )
    player_2 = SimpleHeuristicsPlayer(
        battle_format='gen9ou',
        team=
        """
        Dragonite @ Life Orb  
        Ability: Multiscale  
        Tera Type: Fire  
        EVs: 252 Atk / 4 Def / 252 Spe  
        Adamant Nature  
        - Outrage  
        - Fire Punch  
        - Extreme Speed  
        - Dragon Dance  

        Great Tusk @ Booster Energy  
        Ability: Protosynthesis  
        Tera Type: Ghost  
        EVs: 248 HP / 4 Atk / 4 Def / 252 Spe  
        Jolly Nature  
        - Headlong Rush  
        - Ice Spinner  
        - Taunt  
        - Bulk Up  

        Deoxys-Speed @ Focus Sash  
        Ability: Pressure  
        Tera Type: Ghost  
        EVs: 248 HP / 8 Def / 252 Spe  
        Timid Nature  
        IVs: 0 Atk  
        - Taunt  
        - Stealth Rock  
        - Spikes  
        - Skill Swap  

        Gholdengo @ Custap Berry  
        Ability: Good as Gold  
        Tera Type: Fairy  
        EVs: 248 HP / 176 Def / 72 SpA / 12 Spe  
        Modest Nature  
        IVs: 0 Atk  
        - Shadow Ball  
        - Make It Rain  
        - Recover  
        - Nasty Plot  

        Zamazenta @ Life Orb  
        Ability: Dauntless Shield  
        Tera Type: Steel  
        EVs: 252 Atk / 4 SpD / 252 Spe  
        Adamant Nature  
        - Close Combat  
        - Crunch  
        - Heavy Slam  
        - Ice Fang  
        """
    )

    await player_1.battle_against(player_2, n_battles=1)

    # for battle_tag, battle in player_1.battles.items():
    #     print(f"Battle: {battle_tag}")

    # print("Your team:")
    # for pokemon in battle.team.values():
    #     print(pokemon.species, "item: ", pokemon.item)

    #     for i, move in enumerate(pokemon.moves.values()):

    #         if i == 0:
    #             print("     ", move.id, end=", ")

    #         elif i == len(pokemon.moves) - 1:
    #             print(move.id)

    #         else:
    #             print(move.id, end=", ")

    # print("\n-----------------------------------\nOpponent team:")
    # for pokemon in player_2.battles[battle_tag].team.values():
    #     print(pokemon.species, "item: ", pokemon.item)

    #     for i, move in enumerate(pokemon.moves.values()):

    #         if i == 0:
    #             print("     ", move.id, end=", ")

    #         elif i == len(pokemon.moves) - 1:
    #             print(move.id)
                
    #         else:
    #             print(move.id, end=", ")

    print(f"Finished battles: {player_1.n_finished_battles}")
    print(f"Player 1 wins: {player_1.n_won_battles}")
    print(f"Player 2 wins: {player_2.n_won_battles}")


if __name__ == "__main__":
    asyncio.run(main())