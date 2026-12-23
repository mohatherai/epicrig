/*  A login for the website that can only READ EpicRigData. Not run yet: a person with admin rights runs it once.

    Today the website connects with the Windows account that started it, which is an administrator of the whole
    SQL Server. If the site were ever broken into, that account could change or delete every database.

    1. Replace DOMAIN\EpicRigSite with the Windows account that will run the website (not your own account).
    2. Run this file in SQL Server Management Studio.
    3. Start the website under that account. Loading and training scripts keep using your own account.
*/
USE master;
GO
CREATE LOGIN [DOMAIN\EpicRigSite] FROM WINDOWS;
GO
USE EpicRigData;
GO
CREATE USER epicrig_site FOR LOGIN [DOMAIN\EpicRigSite];
CREATE ROLE site_reader;
-- only the four things the website reads (backend/db.py and backend/requirements.py)
GRANT SELECT ON dbo.site_games        TO site_reader;
GRANT SELECT ON dbo.v_training_rows   TO site_reader;
GRANT SELECT ON dbo.requirement_index TO site_reader;
GRANT SELECT ON dbo.site_hardware     TO site_reader;
ALTER ROLE site_reader ADD MEMBER epicrig_site;
GO
