
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
from matplotlib.ticker import MaxNLocator

BASE = Path(__file__).resolve().parent
DATA = BASE / 'results_forecast'
OUT = DATA / 'figures_old'
OUT.mkdir(parents=True, exist_ok=True)
MODELS = ['Naive', 'Holt', 'Holt-Winters', 'SARIMA']
COLORS = {'Naive':'#8994A4','Holt':'#2879A6','Holt-Winters':'#12A89D','SARIMA':'#D28B39'}
REGIONS = {
 'Вінницька область':'Vinnytsia', 'Волинська область':'Volyn',
 'Дніпропетровська область':'Dnipropetrovsk','Донецька область':'Donetsk',
 'Житомирська область':'Zhytomyr','Закарпатська область':'Zakarpattia',
 'Запорізька область':'Zaporizhzhia','Івано-Франківська область':'Ivano-Frankivsk',
 'Київська область':'Kyiv Oblast','Кіровоградська область':'Kirovohrad',
 'Луганська область':'Luhansk','Львівська область':'Lviv',
 'Миколаївська область':'Mykolaiv','Одеська область':'Odesa',
 'Полтавська область':'Poltava','Рівненська область':'Rivne',
 'Сумська область':'Sumy','Тернопільська':'Ternopil',
 'Тернопільська область':'Ternopil','Харківська область':'Kharkiv',
 'Херсонська область':'Kherson','Хмельницька область':'Khmelnytskyi',
 'Черкаська область':'Cherkasy','Чернівецька область':'Chernivtsi',
 'Чернігівська область':'Chernihiv','м. Київ':'Kyiv City',
}
plt.rcParams.update({
 'font.family':'DejaVu Sans', 'font.size':12, 'axes.titlesize':17,
 'axes.labelsize':13, 'xtick.labelsize':11, 'ytick.labelsize':11,
 'legend.fontsize':11, 'figure.facecolor':'white', 'axes.facecolor':'white',
 'axes.spines.top':False, 'axes.spines.right':False,
 'savefig.facecolor':'white'
})

def read(name, required):
    path = DATA / name
    if not path.is_file():
        raise FileNotFoundError(f'Missing {path}. Run hiv_forecast_experiment.py first.')
    df = pd.read_csv(path, dtype={'region_code':'string'}, encoding='utf-8-sig')
    absent = set(required) - set(df.columns)
    if absent:
        raise ValueError(f'{name} is missing columns: {sorted(absent)}')
    return df

def eng(name):
    return REGIONS.get(str(name), str(name))

def save(fig, name):
    fig.savefig(OUT / name, dpi=300, bbox_inches='tight', pad_inches=.25)
    plt.close(fig)
    print('Saved:', OUT / name)

def clean(ax, axis='y'):
    ax.grid(axis=axis, color='#DCE3E9', alpha=.8, linewidth=.8)
    ax.set_axisbelow(True)


def plot_model_metrics(recent):
    # Equal-weight regional average; not pooled case-level accuracy.
    means = recent.groupby('model')[['MAE','RMSE','sMAPE']].mean().reindex(MODELS)
    fig, axes = plt.subplots(1, 3, figsize=(16,5.5), constrained_layout=True)
    for ax, metric, label in zip(axes,['MAE','RMSE','sMAPE'],['MAE (cases)','RMSE (cases)','sMAPE (%)']):
        values = means[metric].dropna()
        bars = ax.bar(values.index, values.values, color=[COLORS[m] for m in values.index], width=.7)
        ax.set_title(metric, fontweight='bold', pad=14)
        ax.set_ylabel(label)
        ax.tick_params(axis='x', rotation=25)
        clean(ax)
        for b in bars:
            ax.annotate(f'{b.get_height():.1f}', (b.get_x()+b.get_width()/2,b.get_height()),
                        xytext=(0,4), textcoords='offset points', ha='center', fontsize=10)
        ax.set_ylim(0, max(values.max()*1.19, 1))
    fig.suptitle('Model comparison — recent 12 months', fontsize=19, fontweight='bold')
    save(fig, '01_model_comparison.png')


def plot_heatmap(recent):
    mat = recent.pivot_table(index='region_name', columns='model', values='sMAPE', aggfunc='first')
    mat = mat.reindex(columns=MODELS)
    mat.index = [eng(v) for v in mat.index]
    mat = mat.sort_index()
    vals = mat.to_numpy(dtype=float)
    finite = vals[np.isfinite(vals)]
    if not len(finite):
        return
    fig, ax = plt.subplots(figsize=(10, max(9, .43*len(mat)+2)))
    vmax = max(30, float(np.nanpercentile(finite, 95)))
    im = ax.imshow(vals, cmap='YlGnBu', aspect='auto', vmin=0, vmax=vmax)
    ax.set_xticks(np.arange(len(mat.columns)), labels=mat.columns)
    ax.set_yticks(np.arange(len(mat.index)), labels=mat.index)
    ax.tick_params(length=0)
    ax.set_title('Regional forecast error by model — sMAPE (%)', fontweight='bold', pad=18)
    for i in range(vals.shape[0]):
        for j in range(vals.shape[1]):
            if np.isfinite(vals[i,j]):
                ax.text(j,i,f'{vals[i,j]:.1f}',ha='center',va='center',fontsize=9,
                        color='white' if vals[i,j]>vmax*.58 else '#152B3C')
    fig.colorbar(im,ax=ax,shrink=.75,label='sMAPE (%)')
    save(fig,'02_regional_heatmap.png')


def plot_periods(summary):
    frame = summary.dropna(subset=['sMAPE','full_sMAPE']).copy()
    frame['region_en'] = frame['region_name'].map(eng)
    frame = frame.sort_values('sMAPE')
    if frame.empty:
        return
    fig, ax = plt.subplots(figsize=(12,max(8,len(frame)*.42+2)))
    y = np.arange(len(frame))
    ax.barh(y-.18,frame['full_sMAPE'],height=.34,label='Full backtest history',color='#8FA7BC')
    ax.barh(y+.18,frame['sMAPE'],height=.34,label='Recent 12 months',color='#178F91')
    ax.set_yticks(y,frame['region_en'])
    ax.invert_yaxis()
    ax.set_xlabel('sMAPE (%) — selected model per region')
    ax.set_title('Forecast accuracy: full history vs recent period',fontweight='bold',pad=16)
    ax.legend(frameon=False,loc='lower right')
    clean(ax,'x')
    save(fig,'03_full_vs_recent.png')


def plot_winners(summary):
    counts = summary['model'].value_counts().reindex(MODELS,fill_value=0)
    fig,ax=plt.subplots(figsize=(9,5.5))
    bars=ax.bar(counts.index,counts.values,color=[COLORS[m] for m in MODELS],width=.65)
    for b in bars:
        ax.text(b.get_x()+b.get_width()/2,b.get_height()+.15,str(int(b.get_height())),ha='center',fontsize=13,fontweight='bold')
    ax.set_ylabel('Number of regions')
    ax.set_title('Best forecasting model by region',fontweight='bold',pad=18)
    ax.set_ylim(0,max(counts.max()*1.22,1))
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    clean(ax)
    save(fig,'04_best_model_counts.png')


def plot_actual_vs_predicted(backtest, summary):
    backtest = backtest.copy()
    backtest['target_date'] = pd.to_datetime(backtest['target_date'],errors='coerce')
    for _,row in summary.iterrows():
        code = str(row['region_code']).zfill(2)
        model = row['model']
        part=backtest[(backtest['region_code'].astype(str).str.zfill(2)==code) & (backtest['model']==model)].sort_values('target_date')
        if part.empty:
            continue
        fig,ax=plt.subplots(figsize=(12,5.4))
        ax.plot(part['target_date'],part['actual'],label='Observed',color='#26394C',linewidth=2.3)
        ax.plot(part['target_date'],part['prediction'],label=f'Walk-forward: {model}',color=COLORS.get(model,'#148C9C'),linewidth=1.8,alpha=.88)
        # A single genuine future forecast, not a backtest value.
        if pd.notna(row.get('forecast_date')) and pd.notna(row.get('next_month_forecast')):
            date=pd.to_datetime(row['forecast_date'])
            value=float(row['next_month_forecast'])
            ax.scatter([date],[value],color='#C34B44',s=85,zorder=5,label='Next-month forecast')
            ax.axvline(part['target_date'].max(),color='#A7B2BD',linestyle='--',linewidth=1)
        ax.set_title(f'{eng(row["region_name"])} — observed vs predicted',fontweight='bold',pad=15)
        ax.set_ylabel('Reported new HIV cases (monthly)')
        ax.set_xlabel('Month')
        ax.legend(frameon=False,ncol=3,loc='upper right')
        clean(ax)
        fig.autofmt_xdate(rotation=25)
        save(fig,f'05_actual_vs_predicted_{code}.png')


def plot_summary_table(summary):
    table=summary.copy().sort_values('region_name')
    table['Region']=table['region_name'].map(eng)
    table['Forecast']=pd.to_numeric(table['next_month_forecast'],errors='coerce').map(lambda x: f'{x:.1f}' if pd.notna(x) else '—')
    for metric in ['MAE','RMSE','sMAPE']:
        table[metric]=pd.to_numeric(table[metric],errors='coerce').map(lambda x: f'{x:.1f}' if pd.notna(x) else '—')
    fields=['Region','model','MAE','RMSE','sMAPE','Forecast']
    data=table[fields].values.tolist()
    fig,ax=plt.subplots(figsize=(13,max(7,.39*len(data)+1.8)))
    ax.axis('off')
    ax.set_title('Regional forecasting summary — recent 12 months',fontweight='bold',fontsize=18,pad=20)
    t=ax.table(cellText=data,colLabels=['Region','Best model','MAE','RMSE','sMAPE (%)','Next month'],
               loc='center',cellLoc='center',colLoc='center',colWidths=[.25,.19,.12,.12,.15,.17])
    t.auto_set_font_size(False)
    t.set_fontsize(10)
    t.scale(1,1.55)
    for (r,c),cell in t.get_celld().items():
        cell.set_edgecolor('#E0E6ED')
        cell.set_linewidth(.5)
        if r==0:
            cell.set_facecolor('#17324D')
            cell.get_text().set_color('white')
            cell.get_text().set_fontweight('bold')
        elif r%2==0:
            cell.set_facecolor('#F1F5F9')
        if c==0 and r>0:
            cell.get_text().set_ha('left')
    save(fig,'06_regional_summary_table.png')


def main():
    recent=read('metrics_recent.csv',['region_code','region_name','model','MAE','RMSE','sMAPE'])
    summary=read('regional_summary.csv',['region_code','region_name','model','MAE','RMSE','sMAPE','full_sMAPE','next_month_forecast','forecast_date'])
    backtest=read('comparable_backtest.csv',['region_code','model','target_date','actual','prediction'])
    print(f'Regions: {summary.region_code.nunique()}; comparison rows: {len(recent)}')
    plot_model_metrics(recent)
    plot_heatmap(recent)
    plot_periods(summary)
    plot_winners(summary)
    plot_actual_vs_predicted(backtest,summary)
    plot_summary_table(summary)
    print(f'\nAll figures saved to: {OUT}')

if __name__=='__main__':
    main()
