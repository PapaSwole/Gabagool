namespace Gabagool.Casino.Math
{
    /// <summary>
    /// Reel symbols for the first Gabagool slot machine.
    /// Order is part of the paytable contract: weights and payouts use this index.
    /// </summary>
    public enum SlotSymbol : byte
    {
        Cherry = 0,
        Bar = 1,
        Seven = 2,
        Dice = 3,
        Chip = 4
    }
}
