from enum import Enum
from collections import Counter
import config
import builder

def winRateCalc(wins, losses):
    total = wins + losses
    return wins / total if total else 0.0

# Will help track certain statistics through each loop of training
class BattleType(Enum):
    train = 0
    test = 1

# Will help track certain statistics through each loop of training
class StatTracker:
    def __init__(self,name):
        self.name = name
        # Will hold a dict of the total amount of types per generation, along with the generation it comes from
        self.typeDistList = []
        # Will hold tuples of data relating to the total amount of status moves and damaging moves per generation, along with the generation it comes from
        self.statusDistList = []
        # Will hold a list of tuples containing the mean win rate of the whole population, along with the mean of the top performing teams, defined by the variable topTeamsVal
        # Along with the generation it comes from
        self.winDistList = []

    # ---------- functions ----------

    def preUpdate(self, winDist):
        self.updateWinDist(winDist)

    def updateWinDist(self, winDist):
        self.winDistList.append((len(self.winDistList),winDist))

    def postUpdate(self, typeDist, statusDist):
        self.updateTypeDist(typeDist)
        self.updateStatusDist(statusDist)

    def updateTypeDist(self, typeDist):
        self.typeDistList.append((len(self.typeDistList),typeDist))

    def updateStatusDist(self, statusDist):
        self.statusDistList.append((len(self.statusDistList),statusDist))

    # ---------- text ----------

    def winMeanString(self):
        width = 8

        genHeader = "Gen->".ljust(width)
        statusRow = "Overall".ljust(width)
        damageRow = "Top".ljust(width)

        for gen, (overallRate, topRate) in self.winDistList:
            genHeader += str(gen).ljust(width)
            statusRow += (f"{overallRate:.2%}" if overallRate > 0 else "\u00B7").ljust(width)
            damageRow += (f"{topRate:.2%}" if topRate > 0 else "\u00B7").ljust(width)

        return "\n".join([genHeader, statusRow, damageRow])

    def statusAmountString(self):
        width = 8
        genWidth = 5

        genHeader = "Gen->".ljust(width)
        statusRow = "Status".ljust(width)
        damageRow = "Damage".ljust(width)

        for gen, (statusCount, damageCount) in self.statusDistList:
            genHeader += str(gen).ljust(genWidth)
            statusRow += (str(statusCount) if statusCount > 0 else "\u00B7").ljust(genWidth)
            damageRow += (str(damageCount) if damageCount > 0 else "\u00B7").ljust(genWidth)

        return "\n".join([genHeader, statusRow, damageRow])

    def typeChartString(self):
        width = 4
        genWidth = 5
        header = "Gen".ljust(genWidth) + "".join(type[:3].ljust(width) for type in config.ALLTYPES)
        lines = [header]

        for gen, typeDists in self.typeDistList:
            row = str(gen).ljust(genWidth)
            row += "".join((str(typeDists[type]) if typeDists.get(type) else "\u00B7").ljust(width) for type in config.ALLTYPES)
            lines.append(row)

        return "\n".join(lines)    

# Holds a list of pokemon team reports, and helper functions for stuff related to them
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
    @property
    def winTraining(self): return sum(report.winsTraining for report in self.reports)
    @property
    def lossTraining(self): return sum(report.lossesTraining for report in self.reports)

    # ---------- win rates ----------
    @property
    def winRateOU(self):      return winRateCalc(self.winOU, self.lossOU)
    @property
    def winRateRandom(self):  return winRateCalc(self.winRandom, self.lossRandom)
    @property
    def winRateSample(self):  return winRateCalc(self.winSample, self.lossSample)
    @property
    def winRateTraining(self):  return winRateCalc(self.winTraining, self.lossTraining)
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
        names = "".join(t[:3].ljust(width) for t in config.ALLTYPES)
        values = "".join((str(counts[t]) if counts.get(t) else "\u00B7").ljust(width) for t in config.ALLTYPES)
        return names + "\n" + values

    def __str__(self):
        return "\n".join([
            f" -------- {self.name} ({len(self.reports)} teams) -------- ",
            f"vs Sample:   {self.winSample}-{self.lossSample} ({self.winRateSample:.2%})",
            f"vs OU-style: {self.winOU}-{self.lossOU} ({self.winRateOU:.2%})",
            f"vs Random:   {self.winRandom}-{self.lossRandom} ({self.winRateRandom:.2%})",
            f"Overall:     {self.winRateOverall:.2%}",
        ])

# Holds an individual pokemon team report, along with attributes related to their various types of wins and losses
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
        names = "".join(type[:3].ljust(width) for type in config.ALLTYPES)
        values = "".join((str(counts[type]) if counts.get(type) else "\u00B7").ljust(width) for type in config.ALLTYPES)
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