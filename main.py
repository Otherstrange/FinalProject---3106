import asyncio
import time
import random
import builder
import math
import sampleTeams
from collections import Counter
from poke_env.player import SimpleHeuristicsPlayer
from enum import Enum

# node pokemon-showdown start --no-security

block = "\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C\u2B1C"

ALL_TYPES = ["Normal", "Fire", "Water", "Electric", "Grass", "Ice", "Fighting", "Poison", "Ground", "Flying", "Psychic", "Bug", "Rock", "Ghost", "Dragon", "Dark", "Steel", "Fairy"]

def winRateCalc(wins, losses):
    total = wins + losses
    return wins / total if total else 0.0

class BattleType(Enum):
    train = 0
    test = 1

class TeamGroup:
    def __init__(self, name, reports):
        self.name = name
        self.reports = reports

    # ---------- total per opponent type ----------
    @property
    def winOU(self):      return sum(report.winOU for report in self.reports)
    @property
    def lossOU(self):     return sum(report.lossOU for report in self.reports)
    @property
    def winRandom(self):  return sum(report.winRandom for report in self.reports)
    @property
    def lossRandom(self): return sum(report.lossRandom for report in self.reports)
    @property
    def winSample(self):  return sum(report.winSample for report in self.reports)
    @property
    def lossSample(self): return sum(report.lossSample for report in self.reports)

    # ---------- win rates ----------
    @property
    def winRateOU(self):      return winRateCalc(self.winOU, self.lossOU)
    @property
    def winRateRandom(self):  return winRateCalc(self.winRandom, self.lossRandom)
    @property
    def winRateSample(self):  return winRateCalc(self.winSample, self.lossSample)

    @property
    def winRateOverall(self):
        wins = self.winOU + self.winRandom + self.winSample
        losses = self.lossOU + self.lossRandom + self.lossSample
        return winRateCalc(wins, losses)

    # ---------- functions ----------

    def statusMoveAmount(self):
        # We will loop over each team we have, and record its total status and damage moves
        totalStatus = 0
        totalDamage = 0
        for report in self.reports:
            localStatus, localDamage = report.statusMoveAmount()
            totalStatus += localStatus
            totalDamage += localDamage
        return totalStatus, totalDamage

    def typeDistribution(self):
        counts = Counter()
        for report in self.reports:
            counts.update(report.typeDistribution())
        return dict(counts)

    # ---------- text ----------
    def statusAmountString(self):
        totalStatus = totalDamage = 0
        for report in self.reports:
            localStatus, localDamage = report.statusMoveAmount()
            totalStatus+=localStatus
            totalDamage+=localDamage
        return (f"Total status moves: {totalStatus}, total direct damaging moves: {totalDamage}")

    def typeChartString(self):
        width=4
        counts = self.typeDistribution()
        names = "".join(t[:3].ljust(width) for t in ALL_TYPES)
        values = "".join((str(counts[t]) if counts.get(t) else "\u00B7").ljust(width) for t in ALL_TYPES)
        return names + "\n" + values

    def __str__(self):
        return "\n".join([
            f" -------- {self.name} ({len(self.reports)} teams) -------- ",
            f"vs Sample:   {self.winSample}-{self.lossSample} ({self.winRateSample:.2%})",
            f"vs OU-style: {self.winOU}-{self.lossOU} ({self.winRateOU:.2%})",
            f"vs Random:   {self.winRandom}-{self.lossRandom} ({self.winRateRandom:.2%})",
            f"Overall:     {self.winRateOverall:.2%}",
        ])

class TeamReport:
    def __init__(self, team, type,
                 winsTraining=0, lossesTraining=0,
                 winOU=0, lossOU=0,
                 winRandom=0, lossRandom=0,
                 winSample=0, lossSample=0):
        self.team = team
        self.type = type
        self.winsTraining = winsTraining
        self.lossesTraining = lossesTraining
        self.winOU = winOU
        self.lossOU = lossOU
        self.winRandom = winRandom
        self.lossRandom = lossRandom
        self.winSample = winSample
        self.lossSample = lossSample

    # ---------- training ----------
    @property
    def trainingBattles(self):
        return self.winsTraining + self.lossesTraining

    @property
    def winRateTraining(self):
        return winRateCalc(self.winsTraining, self.lossesTraining)

    # ---------- testing, per group ----------
    @property
    def battlesOU(self):
        return self.winOU + self.lossOU

    @property
    def battlesRandom(self):
        return self.winRandom + self.lossRandom

    @property
    def battlesSample(self):
        return self.winSample + self.lossSample

    @property
    def winRateOU(self):
        return winRateCalc(self.winOU, self.lossOU)

    @property
    def winRateRandom(self):
        return winRateCalc(self.winRandom, self.lossRandom)

    @property
    def winRateSample(self):
        return winRateCalc(self.winSample, self.lossSample)

    # ---------- testing, combined ----------
    @property
    def testingWins(self):
        return self.winOU + self.winRandom + self.winSample

    @property
    def testingLosses(self):
        return self.lossOU + self.lossRandom + self.lossSample

    @property
    def testingBattles(self):
        return self.testingWins + self.testingLosses

    @property
    def testingWinRate(self):
        return winRateCalc(self.testingWins, self.testingLosses)

    # ---------- functions ----------
    def statusMoveAmount(self):
        # We will loop over the moves each Pokemon in our team has, and report back both the total amount of status moves, as well as non-status moves
        totalStatus = 0
        totalDamage = 0
        for name, (setName, setInfo) in self.team:
            for move in setInfo["moves"]:
                # If the helper function says it is a status move
                if builder.isStatusMove(move):
                    totalStatus += 1
                else:
                    totalDamage += 1
        return totalStatus, totalDamage

    def typeDistribution(self):
        counts = Counter()
        for name, (setName, setInfo) in self.team:
            counts.update(builder.pokemonTypes(name))
        return dict(counts)

    def resetTrainingStats(self):
        self.winsTraining = 0
        self.lossesTraining = 0

    def resetTestingStats(self):
        self.winOU = self.lossOU = 0
        self.winRandom = self.lossRandom = 0
        self.winSample = self.lossSample = 0

    def printTrainingStats(self):
        print(self.__str__())

    def printTestingStats(self):
        print(self.testingString())

    # ---------- text ----------
    def teamString(self):
        return " | ".join(f"{mon} ({setInfo[0]})" for mon, setInfo in self.team)

    def statusAmountString(self):
        totalStatus, totalDamage = self.statusMoveAmount()
        return (f"Total status moves: {totalStatus}, total direct damaging moves: {totalDamage}")

    def typeChartString(self):
        counts = self.typeDistribution()
        width = 4
        names = "".join(type[:3].ljust(width) for type in ALL_TYPES)
        values = "".join((str(counts[type]) if counts.get(type) else "\u00B7").ljust(width) for type in ALL_TYPES)
        return names + "\n" + values

    def microBreakdownString(self):
        rates = " | ".join([
            f"Sample {self.winRateSample:.0%}",
            f"OU {self.winRateOU:.0%}",
            f"Random {self.winRateRandom:.0%}",
            f"Overall {self.testingWinRate:.0%}",
        ])
        return " | ".join(f"{mon}" for mon, setInfo in self.team) + "  \u2B1C  " + rates

    def testingString(self):
        return "\n".join([
            " -------- Testing Results -------- ",
            f"vs Sample: {self.winSample}-{self.lossSample} ({self.winRateSample:.2%})",
            f"vs OU-style: {self.winOU}-{self.lossOU} ({self.winRateOU:.2%})",
            f"vs Random: {self.winRandom}-{self.lossRandom} ({self.winRateRandom:.2%})",
            f"Overall: {self.testingWins}-{self.testingLosses} ({self.testingWinRate:.2%})",
        ])

    def __str__(self):
        return "\n".join([
            " -------- Info About Current Team -------- ",
            f"Training Wins: {self.winsTraining} | Training Losses: {self.lossesTraining} | Winrate: {self.winRateTraining:.2%}",
            " Current Team:",
            self.teamString(),
        ])

async def main():

    # Determines how many initial teams there are
    basePopulationNum = 30
    # Determines how many opponent teams are generated, and as a result, how many battles occur for each generated training team
    numTrainingBattles = 128
    # Determines how many opponents of each team type are generated for testing
    numTestingBattles = 256
    # Determines the max amount of training loops
    maxTraining = 10
    # Determines the amount of kept teams during each training iteration
    topTeamsVal = 0.2
    # Determines the odds of Pokemon mutation occurring, swapping one mon for another
    monMutateChance = 0.2
    # Determines the odds of set mutation occurring, swapping the set of a given mon for a different set it has
    setMutateChance = 0.2
    # Determines the amount of pairs of players and opponents
    numPairs = 8
    # Determines the amount of timing test runs
    timingTest = 5
    # Seed for repeated testing of the same teams. Set to None for no seed
    teamSeed = 100
    # Split for generated OU teams and random teams
    ouSplit = 0.75
    # Variable that determines if input is asked at each breakdown
    boolAskForInput = False
    # If set to True, auto sets some vals for testing purposes, to make everything go faster
    testing_vals = True

    if (testing_vals):
        basePopulationNum = 8
        numTrainingBattles = 8
        numTestingBattles = 8
        maxTraining = 1
        boolAskForInput = False

    # We generate our starting teams. makePopulation will split the generated team types evenly unless specified otherwise, so for now we get an even split
    trainTeamReportGroup = TeamGroup("Training Reports",makePopulation(basePopulationNum,seed=teamSeed,ouFraction=ouSplit))

    # Same for our opponents
    opponentTeamReportGroup = TeamGroup("Opponent Reports",makePopulation(numTrainingBattles,seed=teamSeed,ouFraction=ouSplit))

    # Next we will create our player agents. Battling is a little costly of time, so we run battles equal to the amount of pairs at a time.
    # To do this, we will generate players who will use the training teams, and opponents, in batches.
    trainingPlayers = [SimpleHeuristicsPlayer(battle_format='gen9ou') for i in range(numPairs)]
    opponentPlayers = [SimpleHeuristicsPlayer(battle_format='gen9ou') for i in range(numPairs)]

    # start = time.perf_counter()

    print(f"{block} Initial Breakdown {block}")
    # and run a little visual report
    teamsBreakdown(trainTeamReportGroup, askForInput=boolAskForInput)

    # await timingPairTest(trainTeamReports,opponentTeamReports,trainingPlayers,opponentPlayers,numBattles=numBattles,numPairs=numPairs, loopAmount=timingTest)

    # Okay now we start trainin! Queue training music!!!!
    for j in range(maxTraining):

        # For each iteration, we start with some good ol' fashion battling, so we can collect data on who performed best
        await runTraining(trainTeamReportGroup,opponentTeamReportGroup,trainingPlayers,opponentPlayers,numBattles=numTrainingBattles,numPairs=numPairs)

        # Speaking of, once that is done, we grab the top 20% of performing teams. To do that first, we must order them
        bestPerformingTeams = sorted(trainTeamReportGroup.reports, key=lambda currTeamReport: currTeamReport.winRateTraining, reverse=True)

        # Now with them in a list, we keep only the top 20% 
        bestPerformingTeams = bestPerformingTeams[0:math.ceil(len(bestPerformingTeams)*topTeamsVal)]

        # If we are on the last loop, there is no more need for breeding, so we just take the top 20 and move on
        if j != maxTraining - 1:

            # Time for some good ol crossover, randomly picking parents from the top 20 to pair with each other til we have enough
            for i in range(basePopulationNum - len(bestPerformingTeams)):

                randomParent1, randomParent2 = random.sample(bestPerformingTeams, 2)

                # Yayyy now we crossover! Time for reproduction! 
                childTeam = builder.crossTeams(randomParent1.team,randomParent2.team)

                # We also roll the dice to see if we mutate the baby
                if random.random() < monMutateChance:
                    builder.mutateTeam(childTeam, builder.TeamType.Random)

                # As well as a random set on that team
                if random.random() < setMutateChance:
                    builder.mutateSet(childTeam)

                # Then we append that child to our bestPerformingTeams list!! First putting it in its own teamreport 
                childTeamReport = TeamReport(childTeam,builder.TeamType.ChildTeam)
                bestPerformingTeams.append(childTeamReport)

                # Reassign trainTeamReports to be of the new population
                trainTeamReportGroup.reports = bestPerformingTeams

                print(f"{block} Iteration {j} Breakdown {block}")
                # and run a little visual report
                teamsBreakdown(trainTeamReportGroup, askForInput=boolAskForInput)

                # Before continuing, we reset the training stats for each team
                for team in trainTeamReportGroup.reports:
                    team.resetTrainingStats()

        else:
            # In the case it is the last loop, we simply reassign the top 20 teams to our group for testing
            trainTeamReportGroup.reports = bestPerformingTeams


    print(f"{block} TRAINING OVER, TIME TO TEST! {block}")

    print(f"{block} Training Breakdown {block}")
    # and run a little visual report
    teamsBreakdown(trainTeamReportGroup, askForInput=boolAskForInput)

    # For testing, we will need a new batch of random teams, and ou teams. Additionally, we will bring in our sample teams from Smogon
    testRandomReports = TeamGroup("test",makePopulation(numTestingBattles,seed=teamSeed,ouFraction=0.0))
    testOUReports = TeamGroup("test",makePopulation(numTestingBattles,seed=teamSeed,ouFraction=1.0))
    testSampleReports = TeamGroup("test",[TeamReport(team=team, type=builder.TeamType.SampleTeam) for team in sampleTeams.teams])
    
    await runTesting(trainTeamReportGroup,testRandomReports,testOUReports,testSampleReports,trainingPlayers,opponentPlayers,numTestingBattles,numPairs)

    # Additionally, we need both random teams and OU teams to use as a baseline for comparison to the generated teams. Our helper function will help with that
    baselineOUTeamReports = await createBaselines(basePopulationNum,testRandomReports,testOUReports,testSampleReports,trainingPlayers,opponentPlayers,numTestingBattles,numPairs,1)
    baselineOUTeamReports.name = "Baseline OU"
    baselineRandomTeamReports = await createBaselines(basePopulationNum,testRandomReports,testOUReports,testSampleReports,trainingPlayers,opponentPlayers,numTestingBattles,numPairs,0)
    baselineRandomTeamReports.name = "Baseline Random"

    testBreakdown(trainTeamReportGroup, baselineOUTeamReports, baselineRandomTeamReports)

    # elapsedTime = time.perf_counter() - start
    # print(f"{elapsedTime:.1f}s total for pairs {numPairs}")

async def runTraining(inTrainReportGroup, inOppReportGroup, trainPlayers, oppPlayers, numBattles, numPairs):

    for curTrainingTeamReport in inTrainReportGroup.reports:
        # Let's fire up the meat grinder and get to some training
        await runBattleSet(curTrainingTeamReport,inOppReportGroup,trainPlayers,oppPlayers,numPairs, BattleType.train)

async def runTesting(inTrainReportGroup, inOppRandomReportGroup, inOppOUReportGroup, inSampleReportGroup, trainPlayers, oppPlayers, numTestBattles, numPairs):

    # It's time for our trained teams to perform against a gaunlet of testing teams
    for curTrainingTeamReport in inTrainReportGroup.reports:
        # Gaunlet time!!! This one is for randomly generated teams
        await runBattleSet(curTrainingTeamReport,inOppRandomReportGroup,trainPlayers,oppPlayers,numPairs, BattleType.test)

        # Second Gaunlet time!!! This one is for the generated OU Teams
        await runBattleSet(curTrainingTeamReport,inOppOUReportGroup,trainPlayers,oppPlayers,numPairs, BattleType.test)

        # Final gaunlet is against 18 sample teams provided by Smogon for Gen 9 OU. Let's see how they do...
        await runBattleSet(curTrainingTeamReport,inSampleReportGroup,trainPlayers,oppPlayers,numPairs, BattleType.test)

# Function will run battles for one provided team report against the provided opponent reports.
async def runBattleSet(inTeamReport, inOppTeamReportGroup, players, oppPlayers, numPairs, type):

    # All pairs of training players will use the same team for each loop, so we set it here
    currTrainTeamPokePaste = builder.generatePokePaste(inTeamReport.team)

    # Well actually we set it here, the above just makes a PokePaste for the current training team
    for player in players:
        player.update_team(currTrainTeamPokePaste)

    # Then we run the battles, covering all teams provided in the inOppTeamReports
    for i in range(0, len(inOppTeamReportGroup.reports), numPairs):

        # We first gather the opponent teams for the current round, which are stored in the opponentTeams list
        roundTeamReports = inOppTeamReportGroup.reports[i:i + numPairs]

        # then we pair together each player, opponent, and the opponent's respective team for convenience
        matches = list(zip(players, oppPlayers, roundTeamReports))

        # Update each opponent's team
        for player, opponent, opponentReport in matches:
            opponent.update_team(builder.generatePokePaste(opponentReport.team))

        # Then finally send them off to fight
        await asyncio.gather(*(
            player.battle_against(opponent, n_battles=1)
            for player, opponent, opponentReport in matches
        ))

        # Once each fight is over, we record the results
        for player, opponent, opponentReport in matches:

            # Depending on the type of battle, either training or testing, we save the results to different places
            match type:

                # Training results are saved to the same variable
                case BattleType.train:

                    inTeamReport.winsTraining += player.n_won_battles
                    inTeamReport.lossesTraining += opponent.n_won_battles

                # Testing results are saved to their respective variables for analysis
                case BattleType.test:

                    # Since this is a general function, we must record the results to the proper location depending on what is specified
                    match opponentReport.type:

                        case builder.TeamType.Random:
                            inTeamReport.winRandom += player.n_won_battles
                            inTeamReport.lossRandom += opponent.n_won_battles

                        case builder.TeamType.OU:
                            inTeamReport.winOU += player.n_won_battles
                            inTeamReport.lossOU += opponent.n_won_battles

                        case builder.TeamType.SampleTeam:
                            inTeamReport.winSample += player.n_won_battles
                            inTeamReport.lossSample += opponent.n_won_battles

                        case _:
                            raise ValueError(f"Unknown team type: {opponentReport.type}")

            # We don't really need the stats on each player to be anything, so we reset them for the next loop
            player.reset_battles()
            opponent.reset_battles()

async def createBaselines(baselineSize, inOppRandomReportGroup, inOppOUReportGroup, inSampleReportGroup, baselinePlayers, oppPlayers, numTestBattles, numPairs, ouFrac, seed=None):

    # first we create the baseline reports, using the specified ou fraction.
    baselineTeamReportGroup = TeamGroup("baseline report",makePopulation(baselineSize,seed=seed,ouFraction=ouFrac))

    # Then run them through testing
    await runTesting(baselineTeamReportGroup,inOppRandomReportGroup,inOppOUReportGroup,inSampleReportGroup,baselinePlayers,oppPlayers,numTestBattles,numPairs)

    # Finally, return the object
    return baselineTeamReportGroup

def teamsBreakdown(inTeamReportGroup, askForInput=False):
    print("---------------------------------------------------------------------------------------------------------")
    for team in inTeamReportGroup.reports:
        print(team)
        print("---------------------------------------------------------------------------------------------------------")
    if askForInput:
        input("Press enter to continue...")

def testBreakdown(inTeamReportGroup, baselineOUReportGroup, baselineRandomReportGroup):
    reports = inTeamReportGroup.reports

    # We will continually run this loop until the user requests it be broken
    while True:
        print("\n" * 60)
        print(f"{block} TEST REPORT {block}")
        print(inTeamReportGroup)
        print(baselineOUReportGroup)
        print(baselineRandomReportGroup)
        print()

        print(inTeamReportGroup.statusAmountString())
        print(inTeamReportGroup.typeChartString())
        print()

        for i, report in enumerate(reports):
            print(f"{i}: {report.microBreakdownString()}")
        print()

        text = input(f"Enter a team id (0-{len(reports) - 1}) to view it, or q to quit: ").strip().lower()

        # Return if the user wants to exit
        if text == "q":
            return

        # Get mad at them for stupidity
        if not text.isdigit():
            input("Please enter a number or q. Press enter...")
            continue

        # Otherwise, they have provided a number, though possibly not one that corresponds to an id
        teamId = int(text)

        # Yell at them if they provide the wrong id
        if not 0 <= teamId < len(reports):
            input("No team with that id. Press enter...")
            continue

        specificTeamViewer(reports[teamId], teamId)

def specificTeamViewer(team, teamId):

    # We will continually run this loop until the user requests it be broken.
    while True:
        print("\n" * 60)
        print(team.testingString())
        print(team.teamString())
        print(team.statusAmountString())
        print(team.typeChartString())
        print()
        print(f"Team {teamId}:  [p] pokepaste   [b] back")
        choice = input("> ").strip().lower()

        if choice == "p":
            print("\n" * 60)
            print(builder.generatePokePaste(team.team))
            input("Press enter to go back...")

        elif choice == "b":
            return

        else:
            input("Unknown option. Press enter...")

def makePopulation(size, ouFraction=0.5, seed=None):

    # We set a seed before generation if we want to repeatedly check the same results. Setting the seed here affects the seed used by builder.py
    if seed is not None:
        random.seed(seed)
        
    amountOU = int(size * ouFraction)
    population = [TeamReport(builder.generateOUTeam(),type=builder.TeamType.OU) for i in range(amountOU)]
    population += [TeamReport(builder.generateRandomLegalTeam(),type=builder.TeamType.Random) for i in range(size - amountOU)]

    # then we set seed to None, just in case we did have a seed
    random.seed(None)

    return population

async def timingPairTest(inTrainReports, inOppReports, trainPlayers, oppPlayers, numBattles, numPairs, loopAmount):

    timingAmounts = []

    for i in range(loopAmount):

        timingStart = time.perf_counter()

        await runTraining(inTrainReports,inOppReports,trainPlayers,oppPlayers,numBattles=numBattles,numPairs=numPairs)

        elapsedTime = time.perf_counter() - timingStart

        timingAmounts.append(elapsedTime)

    average = sum(timingAmounts) / len(timingAmounts)

    print(f"{average:.1f}s average for pairs {numPairs}, loop amount: {loopAmount}")

if __name__ == "__main__":
    asyncio.run(main())