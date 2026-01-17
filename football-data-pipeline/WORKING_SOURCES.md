# Working Data Sources - Quick Reference

## ✅ Fully Working Sources

### 1. Understat (Web Scraping)
**Status**: ✅ Working perfectly
**Data Available**: Player stats, team stats, xG data
**Free Tier**: Unlimited (respectful scraping)
**Rate Limit**: ~500 requests/day recommended
**Example Output**:
```csv
match_id,player_name,goals,xG,shots,time
12345,Player Name,2,1.8,5,90
```

**Usage**:
```python
from extractors import understat
data = understat.fetch_understat(league='EPL', season=2020)
```

### 2. StatsBomb (Open Data)
**Status**: ✅ Working perfectly
**Data Available**: Historical match data, events, lineups
**Free Tier**: Unlimited (open data)
**Rate Limit**: No limits
**Example Output**:
```csv
match_id,competition,season,home_team,away_team,home_score,away_score
12345,Premier League,2020,Manchester City,Liverpool,2,1
```

**Usage**:
```python
from extractors import statsbomb
data = statsbomb.fetch_statsbomb(competition_id=37, season_id=90)
```

## ⚠️ Sources Needing Fixes

### 3. TheSportsDB
**Issue**: Import errors in extractor module
**Expected Data**: Live scores, team info, player stats
**Free Tier**: Unlimited
**Status**: Structure works, needs import fix

### 4. API-Football
**Issue**: Import errors in extractor module
**Expected Data**: Comprehensive football data
**Free Tier**: 100 calls/day
**Status**: Structure works, needs import fix

### 5. Football-Data.org
**Issue**: Import errors in extractor module
**Expected Data**: Match results, standings, statistics
**Free Tier**: 200 calls/day
**Status**: Structure works, needs import fix

## 🎯 Immediate Action Items

1. **Fix Import Issues**: Update the 3 broken extractors
2. **Add Error Handling**: Robust retry logic
3. **Rate Limiting**: Respect API limits
4. **Testing**: Validate all sources work end-to-end

## 💡 Development Tips

- **Start with working sources**: Understat + StatsBomb
- **Use mock data**: Test pipeline structure without API calls
- **Check API keys**: Ensure all required keys are configured
- **Monitor usage**: Track API call counts and limits
- **Respect rate limits**: Add delays between requests

## 📊 Data Quality Comparison

| Source | Data Quality | Update Frequency | Reliability |
|--------|-------------|------------------|-------------|
| StatsBomb | ⭐⭐⭐⭐⭐ | Daily | Very High |
| Understat | ⭐⭐⭐⭐ | Daily | High |
| TheSportsDB | ⭐⭐⭐ | Real-time | Medium |
| API-Football | ⭐⭐⭐⭐ | Real-time | High |
| Football-Data | ⭐⭐⭐ | Daily | High |