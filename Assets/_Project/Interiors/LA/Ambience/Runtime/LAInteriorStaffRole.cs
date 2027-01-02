namespace Gabagool.Interiors.LA
{
    /// <summary>
    /// Cosmetic interior roles. Staff stay on their spawn points; patrons idle nearby.
    /// Vegas roles sit after the original set so existing serialized points keep their values.
    /// </summary>
    public enum LAInteriorStaffRole
    {
        Teller = 0,
        Bartender = 1,
        DJ = 2,
        Cook = 3,
        Cashier = 4,
        Clerk = 5,
        Guard = 6,
        Worker = 7,
        Patron = 8,
        Dealer = 9,
        PitBoss = 10,
        CageCashier = 11,
        Showgirl = 12,
        Performer = 13,
        Officiant = 14,
        PawnBroker = 15,
        BuffetAttendant = 16
    }
}
