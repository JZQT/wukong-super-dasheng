// Independent validator for FUStSuitDesc.data, using the game's own BtlB1 protobuf classes
// (GSE.ProtobufDB.dll + Google.Protobuf.dll + their System.Memory dependencies).
//
//   GseSuitCheck.exe <table.data> [more.data ...]              dump donor and target suits
//   GseSuitCheck.exe --expect-5sets <orig.data> <new.data>     verify v2.8
//   GseSuitCheck.exe --expect-4sets <orig.data> <new.data>     verify v2.1 to v2.7
//
// The patch adds 行者套 (4), 金身套 (10), 玄铁套 (18), and 凡品大圣套 (5)
// to 神珍大圣套 (20). The expected entries are derived from the original
// retail table itself and ordered the same way fustsuit.build_patch() orders them
// (stable sort by TriggerNum; 行者套's red-quality talent 900421 goes on 4 pieces).
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using BtlB1;

internal static class Program
{
    private static int Main(string[] args)
    {
        Console.OutputEncoding = new UTF8Encoding(false);
        if (args.Length == 3 && (args[0] == "--expect-4sets" || args[0] == "--expect-5sets"))
        {
            return ExpectSets(args[1], args[2], args[0] == "--expect-5sets");
        }
        if (args.Length < 1)
        {
            Console.Error.WriteLine("usage: GseSuitCheck.exe <FUStSuitDesc.data> [more.data ...]");
            Console.Error.WriteLine("       GseSuitCheck.exe --expect-5sets <orig.data> <new.data>");
            return 2;
        }
        foreach (string path in args)
        {
            Dump(path);
        }
        return 0;
    }

    private static TBFUStSuitDesc Parse(string path)
    {
        return TBFUStSuitDesc.Parser.ParseFrom(File.ReadAllBytes(path));
    }

    private static void Dump(string path)
    {
        byte[] bytes = File.ReadAllBytes(path);
        TBFUStSuitDesc table = TBFUStSuitDesc.Parser.ParseFrom(bytes);
        Console.WriteLine("FILE " + path);
        Console.WriteLine("  suits=" + table.List.Count + " bytes=" + bytes.Length);
        foreach (FUStSuitDesc s in table.List)
        {
            if (s.ID == 20 || s.ID == 4 || s.ID == 5 || s.ID == 10 || s.ID == 18)
            {
                Console.WriteLine("  suit " + s.ID + " name=" + s.SuitName + " tag=" + s.LocalizationTag
                    + " infos=" + s.SuitInfo.Count
                    + " redTalent=" + s.RedQualityInfo.TalentID
                    + " redAttr=" + s.RedQualityInfo.AttrEffectID
                    + " redDesc=[" + s.RedQualityInfo.RedQualityEffectDesc + "]");
                foreach (FUStSuitInfo i in s.SuitInfo)
                {
                    Console.WriteLine("    trig=" + i.TriggerNum + " attr=" + i.AttrEffectID + " eff=" + i.SuitEffectID + " desc=[" + i.SuitEffectDesc + "]");
                }
            }
        }
    }

    private static bool SameInfo(FUStSuitInfo a, FUStSuitInfo b)
    {
        return a.TriggerNum == b.TriggerNum && a.AttrEffectID == b.AttrEffectID
            && a.SuitEffectID == b.SuitEffectID && a.SuitEffectDesc == b.SuitEffectDesc;
    }

    private static bool SameRed(FUStRedQualityInfo a, FUStRedQualityInfo b)
    {
        return a.AttrEffectID == b.AttrEffectID && a.TalentID == b.TalentID
            && a.RedQualityEffectDesc == b.RedQualityEffectDesc;
    }

    private static bool SameSuit(FUStSuitDesc a, FUStSuitDesc b)
    {
        if (a.ID != b.ID || a.SuitName != b.SuitName || a.LocalizationTag != b.LocalizationTag) return false;
        if (!SameRed(a.RedQualityInfo, b.RedQualityInfo)) return false;
        if (a.SuitInfo.Count != b.SuitInfo.Count) return false;
        for (int i = 0; i < a.SuitInfo.Count; i++)
        {
            if (!SameInfo(a.SuitInfo[i], b.SuitInfo[i])) return false;
        }
        return true;
    }

    // Copy one SuitInfo entry of a source suit, keeping its text/ids and setting the trigger.
    private static FUStSuitInfo ExpectCopy(FUStSuitDesc src, int effectId, int trigger)
    {
        FUStSuitInfo x = src.SuitInfo.First(delegate(FUStSuitInfo i) { return i.SuitEffectID == effectId; });
        FUStSuitInfo e = new FUStSuitInfo();
        e.TriggerNum = trigger;
        e.AttrEffectID = x.AttrEffectID;
        e.SuitEffectID = x.SuitEffectID;
        e.SuitEffectDesc = x.SuitEffectDesc;
        return e;
    }

    // 行者套's red-quality talent has no piece count of its own; this mod puts it on 4 pieces.
    private static FUStSuitInfo ExpectRedTalent(FUStSuitDesc src, int trigger)
    {
        if (src.RedQualityInfo.TalentID == 0) throw new InvalidOperationException("suit " + src.ID + " has no red-quality talent");
        FUStSuitInfo e = new FUStSuitInfo();
        e.TriggerNum = trigger;
        e.SuitEffectID = src.RedQualityInfo.TalentID;
        e.SuitEffectDesc = src.RedQualityInfo.RedQualityEffectDesc;
        return e;
    }

    private static int ExpectSets(string origPath, string newPath, bool includeCommon)
    {
        TBFUStSuitDesc orig = Parse(origPath);
        TBFUStSuitDesc neu = Parse(newPath);
        bool ok = true;

        if (orig.List.Count != neu.List.Count)
        {
            Console.WriteLine("FAIL: suit count " + orig.List.Count + " -> " + neu.List.Count);
            return 1;
        }
        Dictionary<int, FUStSuitDesc> byId = neu.List.ToDictionary(delegate(FUStSuitDesc s) { return s.ID; });
        FUStSuitDesc src4 = orig.List.First(delegate(FUStSuitDesc s) { return s.ID == 4; });
        FUStSuitDesc src10 = orig.List.First(delegate(FUStSuitDesc s) { return s.ID == 10; });
        FUStSuitDesc src18 = orig.List.First(delegate(FUStSuitDesc s) { return s.ID == 18; });
        List<FUStSuitInfo> expected = new List<FUStSuitInfo>
        {
            ExpectCopy(src4, 900411, 2),
            ExpectCopy(src10, 901011, 2),
            ExpectCopy(src18, 901811, 2),
            ExpectCopy(src4, 900412, 4),
            ExpectRedTalent(src4, 4),
            ExpectCopy(src10, 901012, 4),
            ExpectCopy(src18, 901812, 4),
        };
        if (includeCommon)
        {
            FUStSuitDesc src5 = orig.List.Single(s => s.ID == 5);
            FUStSuitInfo defense = src5.SuitInfo.Single();
            if (defense.SuitEffectID != 900511 || defense.TriggerNum != 4)
            {
                Console.WriteLine("FAIL: unexpected retail bonus for suit 5");
                return 1;
            }
            expected.Add(defense);
        }

        foreach (FUStSuitDesc os in orig.List)
        {
            FUStSuitDesc ns;
            if (!byId.TryGetValue(os.ID, out ns))
            {
                Console.WriteLine("FAIL: suit id " + os.ID + " missing in new table");
                ok = false;
                continue;
            }
            if (os.ID != 20)
            {
                if (SameSuit(os, ns))
                {
                    // expected: untouched
                }
                else
                {
                    Console.WriteLine("FAIL: suit id " + os.ID + " (" + os.SuitName + ") changed but should be identical");
                    ok = false;
                }
                continue;
            }

            // Only SuitInfo on suit 20 may change.
            bool sameOther = os.SuitName == ns.SuitName && os.LocalizationTag == ns.LocalizationTag && SameRed(os.RedQualityInfo, ns.RedQualityInfo);
            if (!sameOther)
            {
                Console.WriteLine("FAIL: suit 20 name/tag/RedQualityInfo changed");
                ok = false;
            }
            int n0 = os.SuitInfo.Count;
            if (ns.SuitInfo.Count != n0 + expected.Count)
            {
                Console.WriteLine("FAIL: suit 20 SuitInfo count " + n0 + " -> " + ns.SuitInfo.Count + ", expected " + (n0 + expected.Count));
                ok = false;
                continue;
            }
            bool prefix = true;
            for (int i = 0; i < n0; i++)
            {
                if (!SameInfo(os.SuitInfo[i], ns.SuitInfo[i])) prefix = false;
            }
            if (!prefix)
            {
                Console.WriteLine("FAIL: suit 20 original SuitInfo entries were modified");
                ok = false;
            }

            for (int i = 0; i < expected.Count; i++)
            {
                if (!SameInfo(ns.SuitInfo[n0 + i], expected[i]))
                {
                    Console.WriteLine("FAIL: appended entry #" + (i + 1) + " (effect " + expected[i].SuitEffectID
                        + ", trigger " + expected[i].TriggerNum + ") differs from the expected source");
                    ok = false;
                }
            }
            // All effect IDs must be distinct.
            HashSet<int> effects = new HashSet<int>();
            foreach (FUStSuitInfo i in ns.SuitInfo)
            {
                if (i.SuitEffectID != 0 && !effects.Add(i.SuitEffectID))
                {
                    Console.WriteLine("FAIL: duplicate SuitEffectID " + i.SuitEffectID + " in suit 20");
                    ok = false;
                }
            }

            Console.WriteLine("suit 20 " + ns.SuitName + " (new table):");
            foreach (FUStSuitInfo i in ns.SuitInfo)
            {
                Console.WriteLine("  trig=" + i.TriggerNum + " attr=" + i.AttrEffectID + " eff=" + i.SuitEffectID + " desc=[" + i.SuitEffectDesc + "]");
            }
        }

        // no brand-new suit ids
        if (neu.List.Count != byId.Count)
        {
            Console.WriteLine("FAIL: duplicate suit ids in new table");
            ok = false;
        }

        Console.WriteLine(ok ? "PASS: only suit 20 changed, keeping its original entries and gaining " + expected.Count + " verified effects" : "FAILED");
        return ok ? 0 : 1;
    }
}
