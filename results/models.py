"""
Models that map onto the EXISTING tables in bincom_test.sql.

managed = False tells Django: "these tables already exist, don't create or
change them with migrations". We only read from / insert into them.

The IDs that link tables (lga_id, ward_id, ...) are plain integer columns in
the dump, not real foreign keys, so they are IntegerFields here too.
"""
from django.db import models


class Lga(models.Model):
    uniqueid = models.AutoField(primary_key=True)
    lga_id = models.IntegerField()
    lga_name = models.CharField(max_length=50)
    state_id = models.IntegerField()

    class Meta:
        managed = False
        db_table = "lga"

    def __str__(self):
        return self.lga_name


class Ward(models.Model):
    uniqueid = models.AutoField(primary_key=True)
    ward_id = models.IntegerField()
    ward_name = models.CharField(max_length=50)
    lga_id = models.IntegerField()

    class Meta:
        managed = False
        db_table = "ward"

    def __str__(self):
        return self.ward_name


class PollingUnit(models.Model):
    uniqueid = models.AutoField(primary_key=True)
    polling_unit_id = models.IntegerField()
    ward_id = models.IntegerField()
    lga_id = models.IntegerField()
    uniquewardid = models.IntegerField(null=True)
    polling_unit_number = models.CharField(max_length=50, null=True)
    polling_unit_name = models.CharField(max_length=50, null=True)
    polling_unit_description = models.TextField(null=True)
    lat = models.CharField(max_length=255, null=True)
    long = models.CharField(max_length=255, null=True, db_column="long")
    entered_by_user = models.CharField(max_length=50, null=True)
    date_entered = models.DateTimeField(null=True)
    user_ip_address = models.CharField(max_length=50, null=True)

    class Meta:
        managed = False
        db_table = "polling_unit"

    def __str__(self):
        return self.polling_unit_name or f"Polling unit {self.uniqueid}"


class AnnouncedPuResult(models.Model):
    result_id = models.AutoField(primary_key=True)
    # NOTE: this matches polling_unit.uniqueid (NOT polling_unit_id), stored as text
    polling_unit_uniqueid = models.CharField(max_length=50)
    party_abbreviation = models.CharField(max_length=4)
    party_score = models.IntegerField()
    entered_by_user = models.CharField(max_length=50)
    date_entered = models.DateTimeField()
    user_ip_address = models.CharField(max_length=50)

    class Meta:
        managed = False
        db_table = "announced_pu_results"


class Party(models.Model):
    id = models.AutoField(primary_key=True)
    partyid = models.CharField(max_length=11)
    partyname = models.CharField(max_length=11)

    class Meta:
        managed = False
        db_table = "party"
