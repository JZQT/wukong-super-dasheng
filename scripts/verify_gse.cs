// Independent validator for FUStSuitDesc.data, using the game's own BtlB1 protobuf classes
// (GSE.ProtobufDB.dll + Google.Protobuf.dll + their System.Memory dependencies).
//
//   GseSuitCheck.exe <table.data> [more.data ...]              dump suits 4 and 20
//   GseSuitCheck.exe --expect-xingzhe <orig.data> <new.data>   verify the patch semantically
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
        if (args.Length == 3 && args[0] == "--expect-xingzhe")
        {
            return ExpectXingzhe(args[1], args[2]);
        }
        if (args.Length < 1)
        {
            Console.Error.WriteLine("usage: GseSuitCheck.exe <FUStSuitDesc.data> [more.data ...]");
            Console.Error.WriteLine("       GseSuitCheck.exe --expect-xingzhe <orig.data> <new.data>");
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
            if (s.ID == 20 || s.ID == 4)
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

    private static int ExpectXingzhe(string origPath, string newPath)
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
        FUStSuitDesc src = orig.List.First(delegate(FUStSuitDesc s) { return s.ID == 4; });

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

            // --- suit 20: only SuitInfo gets 3 appended entries, everything else stays ---------
            bool sameOther = os.SuitName == ns.SuitName && os.LocalizationTag == ns.LocalizationTag && SameRed(os.RedQualityInfo, ns.RedQualityInfo);
            if (!sameOther)
            {
                Console.WriteLine("FAIL: suit 20 name/tag/RedQualityInfo changed");
                ok = false;
            }
            int n0 = os.SuitInfo.Count;
            if (ns.SuitInfo.Count != n0 + 3)
            {
                Console.WriteLine("FAIL: suit 20 SuitInfo count " + n0 + " -> " + ns.SuitInfo.Count + ", expected " + (n0 + 3));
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

            // expected additions, derived from 行者套 (suit 4) in the retail table itself
            FUStSuitInfo x411 = src.SuitInfo.First(delegate(FUStSuitInfo i) { return i.SuitEffectID == 900411; });
            FUStSuitInfo x412 = src.SuitInfo.First(delegate(FUStSuitInfo i) { return i.SuitEffectID == 900412; });

            FUStSuitInfo e411 = new FUStSuitInfo();
            e411.TriggerNum = 2; e411.SuitEffectID = x411.SuitEffectID; e411.SuitEffectDesc = x411.SuitEffectDesc;
            FUStSuitInfo e412 = new FUStSuitInfo();
            e412.TriggerNum = 4; e412.SuitEffectID = x412.SuitEffectID; e412.SuitEffectDesc = x412.SuitEffectDesc;
            FUStSuitInfo e421 = new FUStSuitInfo();
            e421.TriggerNum = 4; e421.SuitEffectID = src.RedQualityInfo.TalentID; e421.SuitEffectDesc = src.RedQualityInfo.RedQualityEffectDesc;

            FUStSuitInfo[] expected = new FUStSuitInfo[] { e411, e412, e421 };
            for (int i = 0; i < 3; i++)
            {
                if (!SameInfo(ns.SuitInfo[n0 + i], expected[i]))
                {
                    Console.WriteLine("FAIL: appended entry #" + (i + 1) + " does not match the expected copy of suit 4 data");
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

        Console.WriteLine(ok ? "PASS: all suits except id=20 are identical; id=20 kept its 2 entries and gained exactly the 3 expected entries copied from suit 4" : "FAILED");
        return ok ? 0 : 1;
    }
}
