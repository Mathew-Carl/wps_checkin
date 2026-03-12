from sqlalchemy.orm import declarative_base


# 所有 ORM 模型共享同一个 Base，避免 metadata 分裂导致漏建表。
Base = declarative_base()
