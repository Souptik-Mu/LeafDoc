package com.example.leafdoc.repository;

import com.example.leafdoc.entity.User;
import jakarta.persistence.LockModeType;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.Optional;

public interface UserRepository extends JpaRepository<User,Long> {

    //* INSERT: inherited save(token)

    @Query("""
        SELECT u
        FROM User u
        WHERE u.email = :email
    """)
    Optional<User> findByEmail(
            @Param("email") String email
    );

    Boolean existsByEmail(String email);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("""
        SELECT u
        FROM User u
        WHERE u.id = :id
    """)
    Optional<User> findByIdForUpdate(@Param("id") Long id);

    @Modifying
    @Query("""
        UPDATE User u
        SET u.passwordHash = :passwordHash
        WHERE u.email = :email
    """)
    int updatePasswordHash(
            @Param("email") String email,
            @Param("passwordHash") String passwordHash
    );
}
