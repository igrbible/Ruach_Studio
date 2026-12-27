"""HERESY 3500: where the Russian index is wrong or knows the rare word only. «Перед собой» was read «перёд собой» and «что-то пошло не так»
«по́шло» in the Guided Tour's own voice. On a small index of the test's own, which carries the same wrong forms as the real one: the word its
neighbours decide, the frequent reading marked and named where they do not, two living readings left bare and named; the author's mark, his ё
and his dictionary over all of it; Ukrainian and Belarusian untouched. With the real dictionary here, the same sentences through it too.
python3 lab/test_reader_stress_homographs_3500.py"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reader_dict_build as b  # noqa: E402
import reader_stress as rs  # noqa: E402

A = "́"
KIT = Path(__file__).resolve().parents[1]
bad = []

# what the pass must write, the marks of the words in question only (+ before the stressed vowel, or ё); a word with ? stays bare; after |
# the word it must name as a homograph, nothing there when the neighbours decide
CASES = """
она смотрит п+еред собой |
п+еред домом и п+еред его глазами |
сшили сперва самый перёд, потом зад |
п+еред ДК | перед
что-то пошл+о не так |
дело пошл+о на лад |
звучит п+ошло |
это п+ошло, поверь | пошло
вскоре пошл+о веселее | пошло
пришл+а и ушл+а, время прошл+о, до нас дошл+о |
+именно так, гл+ядя прямо |
вы должн+ы, она должн+а, должн+о быть, это должн+о случиться |
дело сделано как д+олжно |
с+удя по всему |
имей в вид+у, он у всех на вид+у |
с в+иду он прост |
в связ+и с этим, он на связ+и |
два час+а, три с половиной час+а, через два-три час+а, час+а полтора |
около ч+аса |
в первом час+у ночи |
с утр+а до утр+а, в пять утр+а |
раннего +утра |
свет ?утра | утра
два шаг+а и три ряд+а |
не осталось и след+а, без след+а |
времен+а и имен+а, семен+а |
он +умер, все з+амерли |
дверь заперт+а, шкаф з+аперт |
он ус+елся, они расс+елись |
пон+яв и прин+яв, обн+явшись |
происход+ящее, держ+ащий, мол+ящийся |
укр+аденный, постр+иженный |
нашей всел+енной |
он вдруг з+амер | замер
расс+ыпались искры | рассыпались
мы ?отдали долг | отдали
в два счёта, со счёта, все счет+а |
Или так, или эдак |
"""


def run(where, cases):
    for line in cases.strip().split("\n"):
        want, named = [x.strip() for x in line.split("|")]
        plain = want.replace("?", "").replace("+", "").replace("ё", "е")
        got, rep = rs.stress(plain, "ru", user={})
        for w, g in zip(want.split(), got.split()):
            if any(c in w for c in "+ё?") and rs.normal_form(w.replace("?", "")) != g:
                bad.append(f"{where}: «{plain}»: {g}, not {w}")
        names = {h["word"] for h in rep["homographs"]}
        if named and named not in names:
            bad.append(f"{where}: «{plain}»: {named} not named")
        ours = {"перед", "пошло", "должно", "судя", "связи", "часа", "шага", "следа", "замер", "рассыпались", "отдали", "утра", "счета"}
        if not named and names & ours:
            bad.append(f"{where}: «{plain}»: {names & ours} named, the neighbours had decided")


# the wrong and the one-sided forms of the real index, as it has them
WRONG = """перёд по́шло при́шла у́шла про́шло до́шло глядя́ до́лжны до́лжна до́лжно судя́ ви́ду свя́зи ча́са ча́су у́тра ша́га ря́да сле́да време́на име́на семе́на
умёр замёрли запёрта запёрт усёлся рассели́сь по́няв при́няв о́бнявшись происхо́дящее де́ржащий мо́лящийся украдённый пострижённый вселённой заме́р замёр
рассыпа́лись отдали́ счёта именно́й соба́ка соба́ки зво́нить звони́ть за́мок замо́к"""

with tempfile.TemporaryDirectory() as tmp:
    kit = Path(tmp)
    rs.H["kit"] = kit
    rs.Z["con"] = None
    rs.OWN.clear()
    assert rs.stress("Перед собой", "ru")[0] == "Перед собой"     # no dictionary at all: nothing is marked, as before
    src = kit / "ru.txt"
    src.write_text("\n".join(WRONG.split()) + "\nСемёна\tname\nИли́\tname\n", encoding="utf-8")
    b.build("ru", src, rs.own_dir("ru") / "forms.sqlite")
    rs.OWN.clear()
    run("the small index", CASES)

    # the author's mark and his ё over everything, on this word and beside it
    for own in ("по" + A + "шло дело", "пере" + A + "д собой", "перёд собой", "до" + A + "лжно быть", "при" + A + "шла"):
        got, rep = rs.stress(own, "ru")
        if got.split()[0] != own.split()[0] or rep["own"] != 1:
            bad.append(f"the author's «{own}» → «{got}»")
    # the user's dictionary over it too
    rs.dict_set({"lang": "ru", "word": "перед", "form": "перёд"})
    got, rep = rs.stress("Перед собой", "ru")
    if not got.startswith("Перёд") or rep["user"] != 1:
        bad.append("the user's «перёд» → " + got)
    rs.dict_set({"lang": "ru", "word": "перед", "form": ""})
    # the case kept; a name as the index has it; a homograph the index knows left as it was; nothing of ours in other languages
    for text, want in (("ПЕРЕД СОБОЙ", "ПЕ" + A + "РЕД СОБОЙ"), ("Пошло не так", "Пошло" + A + " не так"), ("Встретил Семена", "Встретил Семёна"),
                       ("Замок и собака", "Замок и соба" + A + "ка")):
        got, _ = rs.stress(text, "ru")
        if got != want:
            bad.append(f"«{text}» → «{got}», not «{want}»")
    for lang in ("uk", "be"):
        got, _ = rs.stress("перед именно пошло", lang)
        if got != "перед именно пошло":
            bad.append(f"{lang}: «{got}»")

rs.OWN.clear()
rs.H["kit"] = KIT
rs.Z["con"] = None
if rs.own_ready("ru"):
    run("the real index", CASES)
    if rs.zaliznyak_ready():
        run("the real index and the StarDict", CASES)
else:
    print("test_reader_stress_homographs_3500: the Studio's Russian dictionary is not here, its part skipped")

print("\n".join(bad))
print(("FAILED " + str(len(bad))) if bad else "test_reader_stress_homographs_3500: ok")
sys.exit(1 if bad else 0)
