# Codex Context Cache

İki Codex skilli təkrar kod axtarışını qısaldır. context-cache mənbə sətirlərini yerli SQLite indeksində saxlayır. token-saver tapşırığa uyğun yoxlama üsulunu seçir.

## Quraşdırma

Python 3.10 və ya daha yeni versiya və SQLite FTS5 tələb olunur. Reponu endir. context-cache və token-saver qovluqlarını şəxsi Codex skill qovluğuna köçür (məsələn, Windows-da $HOME/.agents/skills). Yeni söhbətdə $context-cache və ya $token-saver ilə çağır.

## İlk sınaq

Repo qovluğunda icra et.

~~~sh
python context-cache/scripts/lookup.py example orbit
python context-cache/scripts/lookup.py example --map find_orbit
python tests/test_lookup.py context-cache/scripts/lookup.py
~~~

İlk sorğu bir fayl oxuyur. İkinci sorğuda fayl dəyişməyibsə read=0 reused=1 görünür. Bunlar oxunan fayl saylarıdır. Token qənaətinin faizini ayrıca ölçmək lazımdır.

## İmkanlar

- --map funksiya və digər elanların yerini tapır.
- --diff son indeksləmə zamanı aşkarlanmış dəyişikliklərin qısa hissəsini göstərir.
- --error ilə yoxlanmış həlli, --visual ilə əvvəlki vizual müşahidəni yadda saxla və ya çağır. Nümunələr skill təlimatındadır.
- --refresh ilə faylları təkrar oxu. --clear seçilmiş layihə indeksini silir.

İndeks cari qovluqdakı work/context-cache altında saxlanılır və mənbə kodunun parçalarını ehtiva edir. Yalnız uyğun mənbə qovluğunu indekslə. Şəxsi məlumat olan indeksləri paylaşma. Vizual müşahidələrin etibarlılığı 15 dəqiqə ilə məhduddur.
