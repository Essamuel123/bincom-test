from django.contrib import messages
from django.db import transaction
from django.db.models import Sum
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone

from .models import AnnouncedPuResult, Lga, Party, PollingUnit, Ward

DELTA_STATE_ID = 25


def delta_lgas():
    return Lga.objects.filter(state_id=DELTA_STATE_ID).order_by("lga_name")


def party_list():
    """Party abbreviations as stored in announced_pu_results (max 4 chars,
    so 'LABOUR' is stored as 'LABO')."""
    parties = [p.partyid.strip()[:4] for p in Party.objects.order_by("id")]
    if not parties:  # fallback if the party table is empty
        parties = list(AnnouncedPuResult.objects.values_list(
            "party_abbreviation", flat=True).distinct())
    return parties


# ---------- JSON endpoints used by the chained dropdowns ----------

def api_wards(request):
    lga_id = request.GET.get("lga")
    wards = Ward.objects.filter(lga_id=lga_id).order_by("ward_name")
    return JsonResponse({"items": [
        {"id": w.ward_id, "uniqueid": w.uniqueid, "name": w.ward_name} for w in wards
    ]})


def api_units(request):
    units = PollingUnit.objects.filter(
        lga_id=request.GET.get("lga"), ward_id=request.GET.get("ward")
    ).order_by("polling_unit_name")
    return JsonResponse({"items": [
        {"id": u.uniqueid,
         "name": f"{u.polling_unit_name or 'Unnamed'} ({u.polling_unit_number or '-'})"}
        for u in units
    ]})


# ---------- Pages ----------

def home(request):
    return render(request, "results/home.html")


def polling_unit_result(request):
    """Question 1: result for one polling unit."""
    context = {"lgas": delta_lgas()}
    pu_id = request.GET.get("pu")
    if pu_id:
        unit = PollingUnit.objects.filter(uniqueid=pu_id).first()
        rows = AnnouncedPuResult.objects.filter(
            polling_unit_uniqueid=str(pu_id)).order_by("-party_score")
        context.update(
            unit=unit,
            rows=rows,
            total=sum(r.party_score for r in rows),
            lga=Lga.objects.filter(lga_id=unit.lga_id).first() if unit else None,
            ward=Ward.objects.filter(ward_id=unit.ward_id, lga_id=unit.lga_id).first() if unit else None,
        )
    return render(request, "results/polling_unit.html", context)


def lga_result(request):
    """Question 2: sum of all polling unit results in an LGA
    (calculated from announced_pu_results, NOT announced_lga_results)."""
    context = {"lgas": delta_lgas()}
    lga_id = request.GET.get("lga")
    if lga_id:
        # 1. all polling units in this LGA
        unit_ids = PollingUnit.objects.filter(lga_id=lga_id).values_list("uniqueid", flat=True)
        # 2. their results, grouped by party and summed
        rows = (AnnouncedPuResult.objects
                .filter(polling_unit_uniqueid__in=[str(u) for u in unit_ids])
                .values("party_abbreviation")
                .annotate(total=Sum("party_score"))
                .order_by("-total"))
        context.update(
            selected_lga=Lga.objects.filter(lga_id=lga_id).first(),
            rows=rows,
            grand_total=sum(r["total"] for r in rows),
            unit_count=len(unit_ids),
        )
    return render(request, "results/lga_result.html", context)


def new_polling_unit(request):
    """Question 3: store results for ALL parties for a new polling unit."""
    parties = party_list()
    context = {
        "lgas": delta_lgas(),
        "form": request.POST,
        # (party, value-to-show) pairs, so typed scores survive a validation error
        "party_rows": [(pt, request.POST.get(f"score_{pt}", "0")) for pt in parties],
    }

    if request.method == "POST":
        p = request.POST
        errors = []
        lga_id, ward_id = p.get("lga"), p.get("ward")
        name = p.get("pu_name", "").strip()
        number = p.get("pu_number", "").strip()
        entered_by = p.get("entered_by", "").strip()

        ward = Ward.objects.filter(lga_id=lga_id, ward_id=ward_id).first() if lga_id and ward_id else None
        if not ward:
            errors.append("Please choose an LGA and a ward.")
        if not name:
            errors.append("Please enter the polling unit name.")
        if not entered_by:
            errors.append("Please enter your name.")

        scores = {}
        for party in parties:
            raw = p.get(f"score_{party}", "").strip() or "0"
            if not raw.isdigit():
                errors.append(f"Score for {party} must be a whole number (0 or more).")
            else:
                scores[party] = int(raw)

        if errors:
            context["errors"] = errors
            return render(request, "results/new_polling_unit.html", context)

        ip = request.META.get("REMOTE_ADDR", "")
        now = timezone.now()
        next_pu_id = (PollingUnit.objects.filter(lga_id=lga_id, ward_id=ward_id)
                      .order_by("-polling_unit_id").values_list("polling_unit_id", flat=True).first() or 0) + 1

        # atomic: either the unit AND all its results are saved, or nothing is
        with transaction.atomic():
            unit = PollingUnit.objects.create(
                polling_unit_id=next_pu_id, ward_id=ward.ward_id, lga_id=ward.lga_id,
                uniquewardid=ward.uniqueid, polling_unit_number=number,
                polling_unit_name=name, polling_unit_description=p.get("description", "").strip(),
                lat="", long="", entered_by_user=entered_by, date_entered=now, user_ip_address=ip,
            )
            AnnouncedPuResult.objects.bulk_create([
                AnnouncedPuResult(
                    polling_unit_uniqueid=str(unit.uniqueid), party_abbreviation=party,
                    party_score=score, entered_by_user=entered_by, date_entered=now, user_ip_address=ip,
                ) for party, score in scores.items()
            ])

        messages.success(request, f"Saved results for '{name}'.")
        return redirect(f"/polling-unit/?pu={unit.uniqueid}")

    return render(request, "results/new_polling_unit.html", context)
