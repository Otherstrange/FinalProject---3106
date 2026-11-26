from poke_env.data import GenData
import json
import requests
from pathlib import Path
import random
import re
from enum import Enum

pokemonData = GenData.from_gen(9)
pokeDexData = pokemonData

# random.seed(42)

showdownPokedexJSURL = "https://play.pokemonshowdown.com/data/pokedex.js"
sets = requests.get("https://play.pokemonshowdown.com/data/sets/gen9.json").json()
gen9OUStatsURL = "https://www.smogon.com/stats/2026-10/chaos/gen9ou-1825.json"
gen9TierDataURL = "https://play.pokemonshowdown.com/data/formats-data.js"
gen9OUCache = Path("gen9ou_2026-10_1825_chaos.json")
gen9TiersCache = Path("formats-data.json")
pokedexCache = Path("pokedex.json")

cutoffThresholdOU = 4.52
# For now, Pokemon above the OU cutoff threshold divided by 2 will be considered for generating teams using the most popular pokemon.
# I decided on dividing the OU cutoff threshold by 2 because there are many mons that are still common in OU, but just don't make the cut.
cutoffThresholdProject = cutoffThresholdOU / 2 / 100

class TeamType(Enum):
    OU = 0
    LegalTeam = 1

bannedPokemon = {
    'Roaring Moon',
    "Pikachu-Hoenn",
    "Pikachu-Kalos",
    "Pikachu-Partner",
    "Pikachu-Alola",
    "Pikachu-Original",
    "Pikachu-World",
    "Pikachu-Unova",
    "Pikachu-Sinnoh",
}

legalTiers = ['gen9ou','gen9uu','gen9ru','gen9nu','gen9pu']
illegalTiers = {"Uber", "AG", "CAP",'CAP LC','CAP NFE','Illegal','LC','None','NFE','ZU'}
acceptableForms = {'Hisui','Alola','Galar','Hoenn','Kalos','Unova','Paldea','Paldea-Aqua','Paldea-Blaze','Paldea-Combat','Blue-Striped','White-Striped','Speed','Normal','Attack','Defense','Speed','Sandy','Trash','Fan','Heat','Wash','Frost','Mow','Origin','Sky','Therian','Black','White','Large','Small','Super','Dusk','Midnight'}

def loadGen9OUStats():
    if gen9OUCache.exists():
        return json.loads(gen9OUCache.read_text())
    data = requests.get(gen9OUStatsURL, timeout=30).json()
    gen9OUCache.write_text(json.dumps(data))
    return data

def loadLegalTiersStats():
    if gen9TiersCache.exists():
        return json.loads(gen9TiersCache.read_text())
    text = requests.get(gen9TierDataURL, timeout=30).text
    obj = text[text.index("{"): text.rindex("}") + 1]
    obj = re.sub(r'([{,]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:', r'\1"\2":', obj)  # quote keys
    obj = re.sub(r',\s*([}\]])', r'\1', obj)                                 # drop trailing commas
    data = json.loads(obj)
    gen9TiersCache.write_text(json.dumps(data))
    return data

def loadShowdownJS():
    cache = Path(pokedexCache)
    if cache.exists():
        return json.loads(cache.read_text())
    text = requests.get(showdownPokedexJSURL, timeout=30).text
    obj = text[text.index("{"): text.rindex("}") + 1]
    obj = re.sub(r'([{,]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:', r'\1"\2":', obj)
    obj = re.sub(r',\s*([}\]])', r'\1', obj)
    data = json.loads(obj)
    cache.write_text(json.dumps(data))
    return data

def startup():

    showdownPokedex = loadShowdownJS()

    gen9OUData = {
        name: mon
        for name, mon in loadGen9OUStats()["data"].items()
        if mon["usage"] >= cutoffThresholdProject and name not in bannedPokemon
    }

    Gen9LegalTiersData = {
        speciesId for speciesId, info in loadLegalTiersStats().items()
        if info.get("tier") not in illegalTiers
        and not info.get("isNonstandard")
    }

    Gen9LegalTiersData = {
        showdownPokedex[i]["name"] for i in Gen9LegalTiersData if i in showdownPokedex 
        and showdownPokedex[i]["name"] not in bannedPokemon
        and findSets(showdownPokedex[i]['name'])
    }

    return showdownPokedex, gen9OUData, Gen9LegalTiersData

# Helper func for generating a Pokemon from Gen 9 OU
def generateOUMon(gen9Mons):

    # First we get a randomly selected Pokemon
    randomMon = random.choice(gen9Mons)

    # Next we remove it from the list so we can't choose it again (if called from generateOUTeam)
    gen9Mons.remove(randomMon)

    # Since we also need a set, we will convert the keys for the given Pokemon's set to a list so we can choose a random element from it, as some Pokemon have multiple sets
    selectedSetName, selectedSetInfo = random.choice(list(findSets(randomMon).items()))

    # Finally with our Pokemon and set we append it to generatedTeam as a tuple

    return (randomMon,(selectedSetName,selectedSetInfo))

def generateRandomLegalMon(gen9Mons):

    # First we get a randomly selected Pokemon
    randomMon = random.choice(gen9Mons)

    # Next we remove it from the list so we can't choose it again
    gen9Mons.remove(randomMon)

    # Each Pokemon will need a set, so we retrieve all sets for the current mon and randomly select one
    selectedSetName, selectedSetInfo = random.choice(list(findSets(randomMon).items()))

    # With our set and mon we will store them together as a tuple and put it in generatedTeam to be returned at the end
    return (randomMon,(selectedSetName,selectedSetInfo))

def generateOUTeam():

    # Pokemon teams are formatted as a long string usually referred to as a PokePaste. We will generate one here

    # We store each selected Pokemon's set as a string here to be joined later, hopefully to make generating teams more efficient
    generatedTeam = []

    # To do this, random needs something it can randomly select an element from, of which a dictionary is not usable, as it is not indexed by position. So we make a temporary list
    gen9OUDataMonList = list(gen9OUData)

    # Now we will loop 6 times, each time removing a Pokemon and adding it to our chosen Pokemon
    for i in range(6):
        generatedTeam.append(generateOUMon(gen9OUDataMonList))
        
    # Now with all 6 of our Pokemon created, along with their sets, we return the team
    return generatedTeam

def generateRandomLegalTeam():

    # Pokemon teams are formatted as a long string usually referred to as a PokePaste. We will generate one here

    # We will store each selected Pokemon alongside the name of their set.
    generatedTeam = []

    # To do this, random needs something it can randomly select an element from, of which a set is not usable, as it is not indexed by position. So we make a temporary list
    gen9LegalTiersDataMonList = list(Gen9LegalTiersData)

    # Now we will loop 6 times, each time removing a Pokemon and adding it to our chosen Pokemon
    for i in range(6):
        generatedTeam.append(generateRandomLegalMon(gen9LegalTiersDataMonList))

    # Now with all 6 of our Pokemon created, along with their sets, we return the team
    return generatedTeam

def findSets(mon):

    # This will be used to retrieve a Pokemon's set. Just makes the code look a bit nicer
    for tier in legalTiers:

        if mon in sets[tier]['dex'].keys():

            # print(mon,sets[tier]['dex'][mon].keys())
            return sets[tier]['dex'][mon]

    return dict()

def generateSetString(mon, setInfo):

    currentSetList = []

    currentSetList.append(f"{mon} @ {setInfo['item']}")
    currentSetList.append(f"Ability: {setInfo['ability']}")
    currentSetList.append(f"Tera Type: {setInfo['teraType']}")

    EVsStringList = []
    for key in setInfo['evs']:
        EVsStringList.append(f"{setInfo['evs'][key]} {key}")

    currentSetList.append(f"EVs: {" / ".join(EVsStringList)}")

    currentSetList.append(f"{setInfo['nature']} Nature")

    # Generally speaking all Pokemon have their IVs maxed out, though some may have one or two at different levels. We account for that here
    IVsStringList = []
    if 'ivs' in setInfo.keys():
        for key in setInfo['ivs']:
            IVsStringList.append(f"{setInfo['ivs'][key]} {key}")
        currentSetList.append(f"IVs: {" / ".join(IVsStringList)}")

    for moveName in setInfo['moves']:
        currentSetList.append(f"- {moveName}")

    return "\n".join(currentSetList)

def generatePokePaste(team):

    pokePaste = []

    for pokemon, (set, info) in team:
        pokePaste.append(generateSetString(pokemon,info))

    return "\n\n".join(pokePaste) 

def mutateTeam(team, teamType):

    # For mutation, we will swap a random pokemon from the current team with another.
    if teamType == TeamType.OU:

        # We will need a list of mons to retrieve from
        gen9OUDataMonList = list(gen9OUData)

        # Also, we need to remove any Pokemon already on our team
        for pokemon, set in team:
            gen9OUDataMonList.remove(pokemon)

        # Next, we will generate a Pokemon from the same generative category using our modified list
        generatedMon, generatedMonSet = generateOUMon(gen9OUDataMonList)

        # Finally, we randomly select a mon on our team to be swapped
        team[random.randint(0,5)] = (generatedMon, generatedMonSet)

    else:
        
        # We will need a list of mons to retrieve from
        gen9LegalTiersDataMonList = list(Gen9LegalTiersData)

        # Also, we need to remove any Pokemon already on our team
        for pokemon, set in team:
            gen9LegalTiersDataMonList.remove(pokemon)

        # Next, we will generate a Pokemon from the same generative category using our modified list
        generatedMon, generatedMonSet = generateRandomLegalMon(gen9LegalTiersDataMonList)

        # Finally, we randomly select a mon on our team to be swapped
        team[random.randint(0,5)] = (generatedMon, generatedMonSet)

def mutateSet(team):
    # First we need to determine which pokemon can have their sets mutated. A Pokemon with only one set has nothing to mutate to
    multiSetMons = []

    for pokemon, setInfo in team:

        # First we retrieve all sets for the current mon
        currentSets = findSets(pokemon)

        # If the Pokemon has more than 1 set
        if len(currentSets) > 1:
            # We put it on the list of Pokemon with multiple sets
            multiSetMons.append((pokemon,setInfo))

    # Quick check to make sure at least one Pokemon was selected
    if len(multiSetMons) < 1:
        return

    # Now with all Pokemon with swappable sets, we choose one to swap
    selectedMon, selectedMonSet = multiSetMons[random.randint(0,len(multiSetMons)-1)]

    # We then retrieve that mons sets
    availableSets = findSets(selectedMon)

    # Then remove the one it currently has
    availableSets.pop(selectedMonSet[0], None)

    # We then randomly select a set from the remaining sets
    newSetName, newSetInfo = random.choice(list(availableSets.items()))

    # And give it the new set, though we need to put it into the original team 
    for i, item in enumerate(team):

        if team[i][0] == selectedMon:

            team[i] = (selectedMon,(newSetName,newSetInfo))
            break

def crossTeams(team1, team2):

    # Pokemon teams can't have more than 1 of a given Pokemon, so we can't just freely do crossover, we need to determine which mons both teams share

    team1Mons = {name: setInfo for name, setInfo in team1}
    team2Mons = {name: setInfo for name, setInfo in team2}

    # We can then make a set of their keys using only those that match. This effectively retrieves any shared mons
    sharedMons = team1Mons.keys() & team2Mons.keys()

    # print("team1mons-----------------------------")
    # for mon, setInfo in team1:
    #     print(mon,setInfo[0])
    # print("team2mons-----------------------------")
    # for mon, setInfo in team2:
    #     print(mon,setInfo[0])
    # print("shared mons",sharedMons)

    # We now have shared mons, so we can put them into our child team to start
    sharedMonsList = []

    for pokemon in sharedMons:

        # While they may be the same Pokemon, they may not have the same set, so we have to choose which mon to keep
        if random.randint(0,1) == 1:
            sharedMonsList.append((pokemon,team1Mons[pokemon]))
        else:
            sharedMonsList.append((pokemon,team2Mons[pokemon]))
        team1Mons.pop(pokemon)
        team2Mons.pop(pokemon)

    randomSlice = -1

    # Now with the shared mons at the start, and removed from the parent teams (but not the actual parent team variables), we can decide which portion of which to keep for the child
    if len(team1Mons) >= 2:
        randomSlice = random.randint(1, len(team1Mons) - 1)
    elif len(team1Mons) == 1:
        randomSlice = random.randint(0, 1)
    else:
        randomSlice = 0   

    # print("slice taken:",randomSlice)

    team1Slice = 0
    team2Slice = 0

    # For good measure, we will randomize which team gets which side of themselves sliced. I don't think team1 always getting the earlier slice would be problematic, but you never know
    if random.randint(0,1) == 1:
        team1Slice = list(team1Mons.items())[0:randomSlice]
        team2Slice = list(team2Mons.items())[randomSlice:len(team2Mons)]
    else:
        team1Slice = list(team1Mons.items())[randomSlice:len(team2Mons)]       
        team2Slice = list(team2Mons.items())[0:randomSlice]

    # print("given slice of sharedmons:-------------------------------")
    # for mon,setInfo in sharedMonsList:
    #     print(mon, setInfo[0])

    # print("given slice of team1:-------------------------------")
    # for mon,setInfo in team1Slice:
    #     print(mon, setInfo[0])

    # print("given slice of team2:---------------------------------")
    # for mon,setInfo in team2Slice:
    #     print(mon, setInfo[0])

    childTeam = sharedMonsList + team1Slice + team2Slice

    # print("childteam type:",type(childTeam))
    # print("childteam entry type:",type(childTeam[0]))

    # for mon, setInfo in childTeam:
    #     print(mon, setInfo)

    return childTeam


showdownPokedex, gen9OUData, Gen9LegalTiersData = startup()



# team1 = generateOUTeam()
# team2 = generateOUTeam()

# childteam = crossTeams(team1,team2)

# print("\nteam1:---------------------------")
# for mon, setinfo in team1:
#     print(mon,"\n   ",setinfo[0])

# print("\nteam2:---------------------------")
# for mon, setinfo in team2:
#     print(mon,"\n   ",setinfo[0])

# print("\nreturned child team:---------------------------")
# for mon, setinfo in childteam:
#     print(mon,"\n   ",setinfo[0])

# for pokemon, (set, info) in team:
#     print(pokemon, set)

# mutateSet(team)

# mutateTeam(team, TeamType.LegalTeam)

# print("-------------------------------")

# for pokemon, (set, info) in team:
#     print(pokemon, set)

# print(generatePokePaste(ouTeam))

# legalTeam = generateRandomLegalTeam()
# for pokemon, (set, info) in legalTeam:
#     print(pokemon, set)

# print(generatePokePaste(legalTeam))

# smaller6 = 0

# for i in range(100):

#     legalTeam = generateRandomLegalTeam()

#     if len(legalTeam) < 6:
#         smaller6 += 1
#         print("NEW TEAM---------------------------------------------------------------------------------------------------")
#         for pokemon, set in legalTeam:
#             print(pokemon, set)

# print("teams less than 6:",smaller6)



# print(generatePokePaste(legalTeam))