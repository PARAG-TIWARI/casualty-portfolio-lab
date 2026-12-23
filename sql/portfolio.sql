-- One snapshot per reporting code, line, accident year and development age.
CREATE UNIQUE INDEX snapshot_key ON filings(GRCODE,LOB,AccidentYear,DevelopmentLag);
CREATE TABLE triangle AS
SELECT lines.line, AccidentYear AS year, DevelopmentLag AS age,
       DevelopmentYear AS valuation, COUNT(*) AS entities,
       SUM(EarnedPremNet) AS premium, SUM(CumPaidLoss) AS paid,
       SUM(IncurredLosses) AS incurred
FROM filings JOIN lines ON filings.LOB=lines.code
GROUP BY lines.line, AccidentYear, DevelopmentLag, DevelopmentYear;

-- Compute changes within a cohort. Do not sum cumulative values across ages.
CREATE VIEW development AS
SELECT *, paid - COALESCE(LAG(paid) OVER (
    PARTITION BY line, year ORDER BY age),0) AS incremental,
    100.0 * paid / NULLIF(premium,0) AS paid_ratio
FROM triangle;

-- Both observations of a link must have been available at the cutoff.
CREATE VIEW factors AS
SELECT a.line,a.age,COUNT(*) AS pairs,
       1.0*SUM(b.paid)/NULLIF(SUM(a.paid),0) AS factor
FROM triangle a JOIN triangle b
ON a.line=b.line AND a.year=b.year AND b.age=a.age+1
WHERE b.valuation<=2007
GROUP BY a.line,a.age;
